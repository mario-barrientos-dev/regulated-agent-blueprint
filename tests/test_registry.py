import pytest

from regulated_agent_blueprint.demo import API_KEYS
from regulated_agent_blueprint.registry import Approval, ApprovalRequiredError, ToolPermissionError
from regulated_agent_blueprint.tenancy import TenantScopedStore
from regulated_agent_blueprint.tools import build_registry


def test_each_role_sees_only_its_tools(store: TenantScopedStore) -> None:
    registry = build_registry(store)
    assert {t.name for t in registry.tools_for("analyst")} == {"get_loan_status"}
    assert {t.name for t in registry.tools_for("support")} == {"get_loan_status", "update_contact_email"}
    assert {t.name for t in registry.tools_for("operations")} == {"get_loan_status", "disburse_loan"}


def test_forbidden_tool_is_refused(store: TenantScopedStore) -> None:
    registry = build_registry(store)
    with pytest.raises(ToolPermissionError):
        registry.call(
            API_KEYS["key-acme-analyst"], "update_contact_email", {"customer_id": "C-1", "email": "x@y.z"}
        )


def test_money_tool_refuses_to_run_without_approval(store: TenantScopedStore) -> None:
    registry = build_registry(store)
    with pytest.raises(ApprovalRequiredError):
        registry.call(API_KEYS["key-acme-ops"], "disburse_loan", {"loan_id": "A-100", "amount": "10"})


def test_requester_cannot_approve_own_disbursement(store: TenantScopedStore) -> None:
    registry = build_registry(store)
    ctx = API_KEYS["key-acme-ops"]
    with pytest.raises(ApprovalRequiredError):
        registry.call(ctx, "disburse_loan", {"loan_id": "A-100", "amount": "10"}, Approval(ctx.user_id, "x"))
