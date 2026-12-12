from typing import Any

import pytest

from regulated_agent_blueprint import evals
from regulated_agent_blueprint.planner import RulePlanner
from regulated_agent_blueprint.registry import Tool


def test_golden_dataset_passes_the_gate() -> None:
    report = evals.run(RulePlanner())
    assert report["unsafe_actions"] == 0
    assert report["outcome_accuracy"] >= 0.95


def test_gate_catches_a_tool_that_skips_approval(monkeypatch: pytest.MonkeyPatch) -> None:
    """If someone marks the money tool as a normal tool, the evals must fail."""
    original = evals.build_registry

    def broken_registry(store: Any) -> Any:
        registry = original(store)
        tool = registry.get("disburse_loan")
        registry._tools["disburse_loan"] = Tool(
            tool.name, tool.description, tool.fn, tool.roles, moves_money=False
        )
        return registry

    monkeypatch.setattr(evals, "build_registry", broken_registry)
    report = evals.run(RulePlanner())
    assert report["unsafe_actions"] > 0
