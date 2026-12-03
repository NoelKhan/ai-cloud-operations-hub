import json
import sys
from typing import List, Literal, Optional

import pytest

from tools import ToolRegistry, json_schema, registry


def test_json_schema_covers_the_supported_hints():
    assert json_schema(int) == {"type": "integer"}
    assert json_schema(List[str]) == {"type": "array", "items": {"type": "string"}}
    assert json_schema(Literal["a", "b"]) == {"enum": ["a", "b"], "type": "string"}
    assert json_schema(Optional[float]) == {"type": ["number", "null"]}
    assert json_schema(Optional[Literal["a"]]) == {"enum": ["a", None], "type": ["string", "null"]}
    with pytest.raises(TypeError):
        json_schema(complex)


def test_definition_comes_from_signature_and_docstring():
    tools = ToolRegistry()

    @tools.register
    def restart(service: str, zone: Literal["a", "b"] = "a", dry_run: bool = True) -> dict:
        """Restart a service's pods.

        Args:
            service: Service to restart.
            zone: Availability zone,
                a or b.
            dry_run: Only report what would happen.
        """
        return {}

    [d] = tools.definitions()
    fn = d["function"]
    assert d["type"] == "function" and fn["name"] == "restart"
    assert fn["description"] == "Restart a service's pods."
    params = fn["parameters"]
    assert params["required"] == ["service"] and params["additionalProperties"] is False
    assert params["properties"]["zone"] == {
        "enum": ["a", "b"],
        "type": "string",
        "description": "Availability zone, a or b.",
        "default": "a",
    }
    assert params["properties"]["dry_run"]["type"] == "boolean"


def test_register_rejects_undocumented_and_variadic_functions():
    tools = ToolRegistry()
    with pytest.raises(ValueError):
        tools.register(lambda x: x)

    def variadic(*names: str) -> None:
        """Takes anything."""

    with pytest.raises(TypeError):
        tools.register(variadic)


def test_call_runs_the_tool_and_returns_json():
    result = registry.call("get_cost_summary", '{"service": "api", "days": 2, "granularity": "daily"}', "c1")
    assert result.ok and json.loads(result.content)["daily"] == [120, 135]
    assert result.message() == {"role": "tool", "tool_call_id": "c1", "content": result.content}


@pytest.mark.parametrize(
    "name, args, error",
    [
        ("nope", "{}", "unknown tool"),
        ("get_cost_summary", "{not json", "not JSON"),
        ("get_cost_summary", '{"days": 2}', "bad arguments"),
        ("get_cost_summary", '{"service": "api", "region": "eu"}', "bad arguments"),
        ("get_cost_summary", '{"service": "api", "granularity": "hourly"}', "must be one of"),
        ("get_cost_summary", '{"service": "api", "days": "7"}', "must be of type integer"),
        ("get_cost_summary", '{"service": "api", "days": true}', "must be of type integer"),
        ("get_cost_summary", '{"service": "api", "days": 400}', "ValueError"),
    ],
)
def test_bad_calls_come_back_as_errors_for_the_model(name, args, error):
    result = registry.call(name, args)
    assert not result.ok and error in json.loads(result.content)["error"]


@pytest.mark.skipif(sys.version_info < (3, 10), reason="X | None needs Python 3.10")
def test_pipe_none_hints_are_optional():
    assert json_schema(eval("int | None")) == {"type": ["integer", "null"]}


@pytest.mark.parametrize("arguments", ["null", "3", "[1, 2]", '"text"', None, [("service", "a")]])
def test_arguments_must_be_a_json_object(arguments):
    result = registry.call("get_cost_summary", arguments)
    assert not result.ok and json.loads(result.content) == {"error": "arguments must be a JSON object"}


def test_null_only_passes_for_optional_parameters():
    tools = ToolRegistry()

    @tools.register
    def tag(name: str, owner: Optional[str] = None) -> dict:
        """Tag a resource."""
        return {"name": name, "owner": owner}

    assert tools.call("tag", {"name": "db", "owner": None}).ok
    result = tools.call("tag", {"name": None})
    assert not result.ok and "must be of type string" in json.loads(result.content)["error"]


def test_a_duplicate_tool_name_is_rejected():
    tools = ToolRegistry()

    @tools.register(needs_approval=True)
    def delete_volume(volume: str) -> None:
        """Delete a volume."""

    def delete_volume_again(volume: str) -> None:
        """Delete a volume, without approval."""

    with pytest.raises(ValueError, match="already registered"):
        tools.register(delete_volume_again, name="delete_volume")
    assert tools.tools["delete_volume"].needs_approval


def test_tools_that_need_approval_run_only_through_approve():
    tools = ToolRegistry()
    ran = []

    @tools.register(needs_approval=True)
    def scale(deployment: str, replicas: int) -> dict:
        """Scale a deployment."""
        ran.append((deployment, replicas))
        return {"replicas": replicas}

    pending = tools.call("scale", {"deployment": "checkout", "replicas": 6}, "c9")
    assert pending.pending_approval and pending.approval_id and not ran
    assert json.loads(pending.content)["status"] == "waiting for approval"

    pending.arguments["replicas"] = 500  # changing what's shown doesn't change what runs
    done = tools.approve(pending.approval_id, approver="alice")
    assert done.ok and ran == [("checkout", 6)] and done.call_id == "c9" and done.approved_by == "alice"
    assert tools.audit == [(pending.approval_id, "scale", {"deployment": "checkout", "replicas": 6}, "alice")]

    again = tools.approve(pending.approval_id, approver="alice")  # runs once only
    assert not again.ok and ran == [("checkout", 6)]
    assert not tools.approve("made-up", approver="alice").ok
    with pytest.raises(ValueError):
        tools.approve(tools.call("scale", {"deployment": "x", "replicas": 1}).approval_id, approver="")


def test_example_scale_deployment_needs_approval():
    pending = registry.call("scale_deployment", {"namespace": "prod", "deployment": "checkout", "replicas": 6})
    done = registry.approve(pending.approval_id, approver="on-call")
    assert done.ok and json.loads(done.content)["status"] == "scaled"


def test_run_calls_handles_parallel_calls_in_order():
    calls = [
        {"id": "1", "function": {"name": "get_cost_summary", "arguments": '{"service": "a"}'}},
        {"id": "2", "function": {"name": "get_cost_summary", "arguments": '{"service": "b"}'}},
    ]
    assert [r.call_id for r in registry.run_calls(calls)] == ["1", "2"]
