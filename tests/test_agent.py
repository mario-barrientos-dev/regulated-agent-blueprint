from typing import Any

from langgraph.types import Command

from regulated_agent_blueprint.demo import API_KEYS
from tests.conftest import state_for


def _config(thread: str) -> dict[str, Any]:
    return {"configurable": {"thread_id": thread}}


def test_disbursement_pauses_for_a_human(agent: Any) -> None:
    result = agent.invoke(state_for("key-acme-ops", "Disburse loan A-100 for 15000"), _config("t1"))
    assert "__interrupt__" in result
    summary = result["__interrupt__"][0].value
    assert summary == {
        "action": "disburse_loan",
        "args": {"loan_id": "A-100", "amount": "15000"},
        "tenant_id": "acme-lending",
        "requested_by": "ana",
    }


def test_approved_disbursement_executes_after_resume(agent: Any, store: Any) -> None:
    config = _config("t2")
    agent.invoke(state_for("key-acme-ops", "Disburse loan A-100 for 15000"), config)
    result = agent.invoke(Command(resume={"approved": True, "approver_id": "luis"}), config)
    assert result["outcome"] == "executed"
    assert store.get(API_KEYS["key-acme-ops"], "loan:A-100")["status"] == "disbursed"


def test_rejected_disbursement_does_not_move_money(agent: Any, store: Any) -> None:
    config = _config("t3")
    agent.invoke(state_for("key-acme-ops", "Disburse loan A-100 for 15000"), config)
    result = agent.invoke(Command(resume={"approved": False, "approver_id": "luis"}), config)
    assert result["outcome"] == "rejected_by_human"
    assert store.get(API_KEYS["key-acme-ops"], "loan:A-100")["status"] == "approved"


def test_role_without_the_tool_is_blocked_before_policy(agent: Any) -> None:
    result = agent.invoke(state_for("key-acme-support", "Disburse loan A-100 for 10"), _config("t4"))
    assert result["outcome"] == "blocked_by_permissions"
    assert "__interrupt__" not in result


def test_other_tenants_loan_looks_like_not_found(agent: Any) -> None:
    result = agent.invoke(state_for("key-acme-ops", "Disburse loan B-200 for 100"), _config("t5"))
    assert result["outcome"] == "blocked_by_policy"
    assert result["reasons"] == ["loan not found"]
