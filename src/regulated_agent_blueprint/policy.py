"""Deterministic checks for anything that moves money.

The model can propose a disbursement. Whether it is allowed is decided here,
in plain code that is easy to test and to audit. No LLM call in this module.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

from regulated_agent_blueprint.tenancy import CrossTenantAccessError, TenantContext, TenantScopedStore


@dataclass(frozen=True)
class PolicyDecision:
    allowed: bool
    reasons: tuple[str, ...] = field(default_factory=tuple)
    needs_human_approval: bool = False


@dataclass(frozen=True)
class DisbursementLimits:
    max_amount: Decimal


def check_disbursement(
    ctx: TenantContext,
    store: TenantScopedStore,
    loan_id: str,
    amount: Decimal,
    limits: DisbursementLimits,
) -> PolicyDecision:
    reasons: list[str] = []

    if amount <= 0:
        reasons.append("amount must be positive")
    if amount > limits.max_amount:
        reasons.append(f"amount above tenant limit of {limits.max_amount}")

    try:
        loan = store.get(ctx, f"loan:{loan_id}")
    except (KeyError, CrossTenantAccessError):
        # A loan from another tenant is reported as not found.
        return PolicyDecision(allowed=False, reasons=("loan not found",))

    if loan.get("status") != "approved":
        reasons.append("loan is not in approved status")
    if not loan.get("kyc_verified", False):
        reasons.append("borrower KYC not verified")
    if amount > Decimal(str(loan.get("approved_amount", "0"))):
        reasons.append("amount above approved loan amount")

    if reasons:
        return PolicyDecision(allowed=False, reasons=tuple(reasons))
    # Passing the rules is necessary, not sufficient: a person still signs off.
    return PolicyDecision(allowed=True, needs_human_approval=True)
