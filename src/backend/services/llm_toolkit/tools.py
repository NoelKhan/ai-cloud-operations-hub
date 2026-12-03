"""Function calling: describe Python functions as LLM tools and run the calls a model asks for.

``ToolRegistry`` builds the JSON-schema tool definitions OpenAI-style chat APIs expect
(``{"type": "function", "function": {...}}``) from a function's signature and docstring,
and executes the model's tool calls with validation. A tool marked ``needs_approval``
is never run automatically: the call comes back for a person to confirm, which is how
the hub keeps auto-remediation (scaling, restarts) behind an on-call engineer.

Standard library only; the model call itself lives in the caller (see
docs/llm/FUNCTION_CALLING.md for a complete loop with the OpenAI SDK).
"""

from __future__ import annotations

import inspect
import json
import re
import typing
from dataclasses import dataclass, field
from typing import Any, Callable, Literal

_JSON_TYPES = {str: "string", int: "integer", float: "number", bool: "boolean", dict: "object"}


def _matches(value: Any, schema: dict) -> bool:
    """Shallow JSON-type check of one argument (bool isn't accepted as a number)."""
    kind = schema.get("type")
    if kind is None:
        return True
    if kind == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if kind == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    expected = {"string": str, "boolean": bool, "object": dict, "array": list}[kind]
    return isinstance(value, expected)


def json_schema(annotation: Any) -> dict:
    """JSON schema for a Python type hint: str, int, float, bool, dict, list[X],
    Literal[...] (an enum) and Optional[X]."""
    origin = typing.get_origin(annotation)
    args = typing.get_args(annotation)
    if annotation is inspect.Parameter.empty or annotation is Any:
        return {}
    if origin is Literal:
        kinds = {type(a) for a in args}
        schema: dict = {"enum": list(args)}
        if len(kinds) == 1 and next(iter(kinds)) in _JSON_TYPES:
            schema["type"] = _JSON_TYPES[next(iter(kinds))]
        return schema
    if origin is typing.Union:
        rest = [a for a in args if a is not type(None)]
        return json_schema(rest[0]) if len(rest) == 1 else {}
    if origin in (list, tuple, set) or annotation in (list, tuple, set):
        return {"type": "array", "items": json_schema(args[0])} if args else {"type": "array"}
    if origin is dict:
        return {"type": "object"}
    if annotation in _JSON_TYPES:
        return {"type": _JSON_TYPES[annotation]}
    raise TypeError(f"no JSON schema for {annotation!r}; use a basic type, list, Literal or Optional")


def _doc_parts(func: Callable) -> tuple[str, dict[str, str]]:
    """Summary paragraph and ``Args:`` descriptions from a Google-style docstring."""
    doc = inspect.getdoc(func) or ""
    summary, _, rest = doc.partition("\nArgs:")
    params: dict[str, str] = {}
    name = None
    for line in rest.splitlines():
        m = re.match(r"\s{2,}(\w+)(?: \([^)]*\))?:\s*(.*)", line)
        if m:
            name = m.group(1)
            params[name] = m.group(2).strip()
        elif name and line.strip() and not re.match(r"\S", line):
            params[name] += " " + line.strip()
        elif re.match(r"\S", line):  # next section (Returns:, Raises:) starts
            break
    return " ".join(summary.split()), params


@dataclass
class Tool:
    name: str
    description: str
    parameters: dict
    func: Callable[..., Any]
    needs_approval: bool = False

    def definition(self) -> dict:
        return {
            "type": "function",
            "function": {"name": self.name, "description": self.description, "parameters": self.parameters},
        }


@dataclass
class ToolResult:
    """What to send back to the model for one tool call (role "tool")."""

    call_id: str
    name: str
    content: str
    ok: bool = True
    #: The call wasn't run because the tool needs a person to approve it.
    pending_approval: bool = False
    arguments: dict = field(default_factory=dict)

    def message(self) -> dict:
        return {"role": "tool", "tool_call_id": self.call_id, "content": self.content}


class ToolRegistry:
    def __init__(self) -> None:
        self.tools: dict[str, Tool] = {}

    def register(
        self,
        func: Callable | None = None,
        *,
        name: str | None = None,
        needs_approval: bool = False,
    ):
        """Register ``func`` as a tool; usable as ``@registry.register`` or with options.

        Every parameter needs a type hint the schema can express, and the docstring's
        ``Args:`` section supplies the descriptions the model sees.
        """

        def add(f: Callable) -> Callable:
            summary, docs = _doc_parts(f)
            if not summary:
                raise ValueError(f"{f.__name__}: a tool needs a docstring the model can read")
            hints = typing.get_type_hints(f)
            props: dict[str, dict] = {}
            required: list[str] = []
            for pname, p in inspect.signature(f).parameters.items():
                if p.kind in (p.VAR_POSITIONAL, p.VAR_KEYWORD):
                    raise TypeError(f"{f.__name__}: *args and **kwargs can't be described to a model")
                prop = json_schema(hints.get(pname, p.annotation))
                if pname in docs:
                    prop["description"] = docs[pname]
                if p.default is p.empty:
                    required.append(pname)
                else:
                    prop["default"] = p.default
                props[pname] = prop
            schema = {"type": "object", "properties": props, "required": required, "additionalProperties": False}
            tool = Tool(name or f.__name__, summary, schema, f, needs_approval)
            self.tools[tool.name] = tool
            return f

        return add(func) if func is not None else add

    def definitions(self) -> list[dict]:
        """The ``tools=`` list for a chat-completions request."""
        return [t.definition() for t in self.tools.values()]

    def call(self, name: str, arguments: str | dict, call_id: str = "", approved: bool = False) -> ToolResult:
        """Run one tool call. Errors come back as results for the model to see (it can
        correct the arguments), never as exceptions."""
        tool = self.tools.get(name)
        if tool is None:
            return ToolResult(call_id, name, json.dumps({"error": f"unknown tool {name!r}"}), ok=False)
        try:
            args = json.loads(arguments) if isinstance(arguments, str) else dict(arguments)
        except json.JSONDecodeError as exc:
            return ToolResult(call_id, name, json.dumps({"error": f"arguments are not JSON: {exc}"}), ok=False)
        props = tool.parameters["properties"]
        unknown = sorted(set(args) - set(props))
        missing = [p for p in tool.parameters["required"] if p not in args]
        if unknown or missing:
            error = {"error": "bad arguments", "unknown": unknown, "missing": missing}
            return ToolResult(call_id, name, json.dumps(error), ok=False, arguments=args)
        for key, value in args.items():
            allowed = props[key].get("enum")
            if allowed is not None and value not in allowed:
                error = {"error": f"{key} must be one of {allowed}"}
                return ToolResult(call_id, name, json.dumps(error), ok=False, arguments=args)
            if value is not None and not _matches(value, props[key]):
                error = {"error": f"{key} must be of type {props[key]['type']}"}
                return ToolResult(call_id, name, json.dumps(error), ok=False, arguments=args)
        if tool.needs_approval and not approved:
            note = {"status": "waiting for approval", "tool": name, "arguments": args}
            return ToolResult(call_id, name, json.dumps(note), pending_approval=True, arguments=args)
        try:
            result = tool.func(**args)
        except Exception as exc:  # the model sees the failure and can try something else
            error = {"error": f"{type(exc).__name__}: {exc}"}
            return ToolResult(call_id, name, json.dumps(error), ok=False, arguments=args)
        return ToolResult(call_id, name, json.dumps(result, default=str), arguments=args)

    def run_calls(self, tool_calls: list[dict]) -> list[ToolResult]:
        """Run every tool call from one assistant message (models may ask for several
        at once). Each item is ``{"id", "function": {"name", "arguments"}}``."""
        return [self.call(c["function"]["name"], c["function"]["arguments"], c.get("id", "")) for c in tool_calls]


# Example tools for the hub, with canned data standing in for the cost and Kubernetes APIs.
registry = ToolRegistry()


@registry.register
def get_cost_summary(service: str, days: int = 7, granularity: Literal["daily", "total"] = "total") -> dict:
    """Cloud spend for one service over the last few days.

    Args:
        service: Service name as tagged in billing, e.g. "checkout-api".
        days: How many days back to look, 1-90.
        granularity: "daily" for one figure per day, "total" for the sum.
    """
    if not 1 <= days <= 90:
        raise ValueError("days must be between 1 and 90")
    daily = [round(120 + 15 * (i % 3), 2) for i in range(days)]
    result: dict = {"service": service, "currency": "USD"}
    if granularity == "daily":
        result["daily"] = daily
    else:
        result["total"] = round(sum(daily), 2)
    return result


@registry.register(needs_approval=True)
def scale_deployment(namespace: str, deployment: str, replicas: int) -> dict:
    """Change a Kubernetes deployment's replica count. Needs on-call approval.

    Args:
        namespace: Kubernetes namespace.
        deployment: Deployment name.
        replicas: New replica count, 0-50.
    """
    if not 0 <= replicas <= 50:
        raise ValueError("replicas must be between 0 and 50")
    return {"namespace": namespace, "deployment": deployment, "replicas": replicas, "status": "scaled"}


if __name__ == "__main__":
    print(json.dumps(registry.definitions(), indent=2))
    calls = [
        {"id": "c1", "function": {"name": "get_cost_summary", "arguments": '{"service": "checkout-api", "days": 3}'}},
        {
            "id": "c2",
            "function": {
                "name": "scale_deployment",
                "arguments": '{"namespace": "prod", "deployment": "checkout", "replicas": 6}',
            },
        },
    ]
    for result in registry.run_calls(calls):
        print(result.name, "->", result.content)
