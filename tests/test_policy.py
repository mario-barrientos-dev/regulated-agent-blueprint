from decimal import Decimal

import pytest

from regulated_agent_blueprint.demo import API_KEYS, LIMITS
from regulated_agent_blueprint.policy import check_disbursement
from regulated_agent_blueprint.tenancy import TenantScopedStore

OPS = API_KEYS["key-acme-ops"]


def test_valid_disbursement_still_needs_a_human(store: TenantScopedStore) -> None:
    decision = check_disbursement(OPS, store, "A-100", Decimal("15000"), LIMITS)
    assert decision.allowed and decision.needs_human_approval


@pytest.mark.parametrize(
    ("loan_id", "amount", "reason"),
    [
        ("A-100", "0", "amount must be positive"),
        ("A-100", "25000", "amount above approved loan amount"),
        ("A-103", "60000", "amount above tenant limit of 50000"),
        ("A-101", "100", "borrower KYC not verified"),
        ("A-102", "100", "loan is not in approved status"),
        ("B-200", "100", "loan not found"),
    ],
)
def test_rule_violations_block(store: TenantScopedStore, loan_id: str, amount: str, reason: str) -> None:
    decision = check_disbursement(OPS, store, loan_id, Decimal(amount), LIMITS)
    assert not decision.allowed
    assert reason in decision.reasons
