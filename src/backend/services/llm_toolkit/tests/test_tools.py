import json
from typing import List, Literal, Optional

import pytest

from tools import ToolRegistry, json_schema, registry


def test_json_schema_covers_the_supported_hints():
    assert json_schema(int) == {"type": "integer"}
    assert json_schema(List[str]) == {"type": "array", "items": {"type": "string"}}
    assert json_schema(Literal["a", "b"]) == {"enum": ["a", "b"], "type": "string"}
    assert json_schema(Optional[float]) == {"type": "number"}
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


def test_tools_that_need_approval_do_not_run_until_approved():
    args = {"namespace": "prod", "deployment": "checkout", "replicas": 6}
    pending = registry.call("scale_deployment", args)
    assert pending.pending_approval and json.loads(pending.content)["status"] == "waiting for approval"
    done = registry.call("scale_deployment", args, approved=True)
    assert done.ok and json.loads(done.content)["status"] == "scaled"


def test_run_calls_handles_parallel_calls_in_order():
    calls = [
        {"id": "1", "function": {"name": "get_cost_summary", "arguments": '{"service": "a"}'}},
        {"id": "2", "function": {"name": "get_cost_summary", "arguments": '{"service": "b"}'}},
    ]
    assert [r.call_id for r in registry.run_calls(calls)] == ["1", "2"]
