# Function calling and agents

How a model uses the hub's own APIs (cost data, Kubernetes, tickets) instead of guessing.
This is the basis for the week 9-10 incident automation in the [roadmap](../3MONTH_ROADMAP.md).
The code is [`src/backend/services/llm_toolkit/tools.py`](../../src/backend/services/llm_toolkit/tools.py),
which has tests.

## How it works

1. You send the conversation plus a list of **tool definitions**: a name, a description,
   and a JSON schema for the arguments.
2. The model either answers or replies with one or more **tool calls**: the tool name
   and the arguments as a JSON string.
3. Your code runs each call and sends the results back as `tool` messages.
4. Repeat until the model answers in text.

The model never runs anything itself. Your code decides what actually runs, which is
where validation and approval belong.

## Tool definitions from Python functions

`ToolRegistry` builds the schema from the type hints and the docstring's `Args:`
section, so the definition can't drift from the code:

```python
from typing import Literal

from tools import ToolRegistry  # run from src/backend/services/llm_toolkit/

tools = ToolRegistry()


@tools.register
def get_error_rate(service: str, window: Literal["5m", "1h", "24h"] = "1h") -> dict:
    """HTTP 5xx rate for a service.

    Args:
        service: Service name, e.g. "checkout-api".
        window: Time window to average over.
    """
    return {"service": service, "window": window, "error_rate": 0.012}


print(tools.definitions())
```

`definitions()` returns
`[{"type": "function", "function": {"name": "get_error_rate", "description": ..., "parameters": {...}}}]`.
`required` lists the parameters without defaults, and `additionalProperties` is false.

Schema guidance:

- Names and descriptions are the model's only documentation. Say what the tool is for,
  give units and formats ("ISO date", "USD"), and give an example value.
- Use `Literal[...]` for fixed choices. Enums cut invalid calls sharply.
- Keep tools small and single-purpose. Five clear tools beat one tool with a `mode` argument.

## The complete loop (OpenAI SDK)

Run this from `src/backend/services/llm_toolkit/` (`pip install openai`, and set `OPENAI_API_KEY`):

```python
import json

from openai import OpenAI

from tools import registry  # get_cost_summary, and scale_deployment (needs approval)

client = OpenAI()
messages = [
    {"role": "system", "content": "You are the cloud ops assistant. Use tools for facts."},
    {"role": "user", "content": "What did checkout-api cost over the last 3 days?"},
]

waiting = []  # calls that need a person's approval
for _ in range(5):  # cap the rounds so a confused model can't loop forever
    reply = client.chat.completions.create(
        model="gpt-4o-mini", messages=messages, tools=registry.definitions()
    ).choices[0].message
    if not reply.tool_calls:
        print(reply.content)
        break
    messages.append(reply.model_dump(exclude_none=True))  # the assistant turn with its calls
    for call in reply.tool_calls:
        result = registry.call(call.function.name, call.function.arguments, call.id)
        if result.pending_approval:
            waiting.append(result)
            print("Needs approval:", result.name, json.dumps(result.arguments), result.approval_id)
        messages.append(result.message())
```

Points that matter:

- **Several calls at once.** Models may return several tool calls in one turn (parallel
  calls). Answer every `tool_call_id` before calling the model again.
- **Errors go back to the model.** Unknown tools, bad JSON, arguments that aren't a JSON
  object, missing or extra arguments, wrong types and exceptions all become an
  `{"error": ...}` result, never a crash. The model usually corrects itself on the next turn.
- **Type checks are shallow.** Each argument's top-level JSON type is checked (`null`
  only for `Optional` parameters), not the items of a list or object. Tools validate
  their own ranges and contents.
- **Cap the rounds.** Five rounds is plenty for operations questions.

Other providers use the same idea with different field names. Anthropic's Messages API,
for example, takes `tools=[{"name", "description", "input_schema"}]` and returns
`tool_use` content blocks. The parameters schema `ToolRegistry` builds goes in
`input_schema` unchanged.

## Approval for actions

Reading data is safe. Changing infrastructure is not. Register any tool that changes
state with `needs_approval=True`:

```python
from tools import registry

pending = registry.call("scale_deployment", {"namespace": "prod", "deployment": "checkout", "replicas": 6})
assert pending.pending_approval  # nothing ran; show pending.arguments to the on-call engineer

done = registry.approve(pending.approval_id, approver="alice")  # after they confirm
print(done.content, done.approved_by)
```

`approve` runs exactly the arguments that were validated and shown, once. The approval
is bound to the `approval_id`, not to a flag a caller could pass with different arguments.
A second `approve` with the same id returns an error, and `registry.audit` records each
approved call with its approver.

The model already got a "waiting for approval" result for that `tool_call_id`, so tell
it the outcome in a new message and let it carry on (continuing the loop above):

```python
for result in waiting:
    done = registry.approve(result.approval_id, approver="alice")  # or skip it if rejected
    messages.append({"role": "user", "content": f"The on-call engineer approved {done.name}. Result: {done.content}"})
reply = client.chat.completions.create(model="gpt-4o-mini", messages=messages, tools=registry.definitions())
print(reply.choices[0].message.content)
```

Rules for the hub:

- Never put shell, Python `exec` or arbitrary file-write tools in front of a model.
- Validate ranges in the tool itself (`scale_deployment` rejects more than 50 replicas).
- Log every call with its arguments and who approved it (`registry.audit` holds the approvals).

## Structured output

When you need data rather than an action, use the provider's structured-output mode
(OpenAI `response_format={"type": "json_schema", ...}`). The model is then constrained
to the schema. Where that isn't available, the
[prompting fallback](PROMPTING.md#structured-output) asks for JSON, and you validate
the result.

## Agents

An agent is this loop with more autonomy: the model plans, calls tools, reads the results
and decides the next step (the ReAct pattern: reason, act, observe). For operations work:

- Prefer a **fixed workflow** (retrieve the runbook, gather metrics, draft the steps)
  over an open-ended agent. It is easier to test and to explain afterwards.
- Give an agent read-only tools by default, and put write tools behind approval.
- Evaluate agents on recorded incidents. Did they reach the right runbook and the right
  first action? See [EVALUATION.md](EVALUATION.md).
