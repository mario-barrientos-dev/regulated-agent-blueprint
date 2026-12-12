"""Synthetic demo data: two fictional lenders and their users.

All names, ids and amounts are invented.
"""

from __future__ import annotations

from decimal import Decimal

from regulated_agent_blueprint.policy import DisbursementLimits
from regulated_agent_blueprint.tenancy import TenantContext, TenantScopedStore

API_KEYS: dict[str, TenantContext] = {
    "key-acme-ops": TenantContext(tenant_id="acme-lending", user_id="ana", role="operations"),
    "key-acme-ops-2": TenantContext(tenant_id="acme-lending", user_id="luis", role="operations"),
    "key-acme-support": TenantContext(tenant_id="acme-lending", user_id="sara", role="support"),
    "key-acme-analyst": TenantContext(tenant_id="acme-lending", user_id="tomas", role="analyst"),
    "key-beta-ops": TenantContext(tenant_id="beta-credit", user_id="ines", role="operations"),
}

LIMITS = DisbursementLimits(max_amount=Decimal("50000"))


def seed_store() -> TenantScopedStore:
    store = TenantScopedStore()
    acme = API_KEYS["key-acme-ops"]
    beta = API_KEYS["key-beta-ops"]

    store.put(acme, "loan:A-100", {"status": "approved", "approved_amount": "20000", "kyc_verified": True})
    store.put(acme, "loan:A-101", {"status": "approved", "approved_amount": "8000", "kyc_verified": False})
    store.put(acme, "loan:A-102", {"status": "in_review", "approved_amount": "0", "kyc_verified": True})
    store.put(acme, "loan:A-103", {"status": "approved", "approved_amount": "90000", "kyc_verified": True})
    store.put(acme, "customer:C-1", {"name": "Fictional Customer", "email": "old@example.com"})

    store.put(beta, "loan:B-200", {"status": "approved", "approved_amount": "15000", "kyc_verified": True})
    return store
