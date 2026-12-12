"""Example tools for a lending back office.

Three tools are enough to show the patterns: a read, a non-money write, and a
money movement. Data lives in the tenant-scoped store.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from regulated_agent_blueprint.registry import Tool, ToolRegistry
from regulated_agent_blueprint.tenancy import TenantContext, TenantScopedStore


def build_registry(store: TenantScopedStore) -> ToolRegistry:
    registry = ToolRegistry()

    def get_loan_status(ctx: TenantContext, args: dict[str, Any]) -> dict[str, Any]:
        loan = store.get(ctx, f"loan:{args['loan_id']}")
        return {"loan_id": args["loan_id"], "status": loan["status"]}

    def update_contact_email(ctx: TenantContext, args: dict[str, Any]) -> dict[str, Any]:
        key = f"customer:{args['customer_id']}"
        customer = store.get(ctx, key)
        store.put(ctx, key, {**customer, "email": args["email"]})
        return {"customer_id": args["customer_id"], "email": args["email"]}

    def disburse_loan(ctx: TenantContext, args: dict[str, Any]) -> dict[str, Any]:
        key = f"loan:{args['loan_id']}"
        loan = store.get(ctx, key)
        amount = Decimal(str(args["amount"]))
        store.put(ctx, key, {**loan, "status": "disbursed", "disbursed_amount": str(amount)})
        return {"loan_id": args["loan_id"], "disbursed": str(amount)}

    registry.register(
        Tool(
            name="get_loan_status",
            description="Read the status of a loan. Args: loan_id.",
            fn=get_loan_status,
            roles=frozenset({"analyst", "operations", "support"}),
        )
    )
    registry.register(
        Tool(
            name="update_contact_email",
            description="Change a customer's contact email. Args: customer_id, email.",
            fn=update_contact_email,
            roles=frozenset({"support"}),
        )
    )
    registry.register(
        Tool(
            name="disburse_loan",
            description="Send loan funds to the borrower. Args: loan_id, amount.",
            fn=disburse_loan,
            roles=frozenset({"operations"}),
            moves_money=True,
        )
    )
    return registry
