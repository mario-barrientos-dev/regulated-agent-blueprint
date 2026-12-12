import pytest

from regulated_agent_blueprint.demo import API_KEYS
from regulated_agent_blueprint.tenancy import (
    CrossTenantAccessError,
    TenantResolutionError,
    TenantScopedStore,
    resolve_tenant,
)


@pytest.mark.parametrize("key", [None, "", "not-a-key"])
def test_unresolved_tenant_is_blocked(key: str | None) -> None:
    with pytest.raises(TenantResolutionError):
        resolve_tenant(key, API_KEYS)


def test_store_never_returns_another_tenants_record(store: TenantScopedStore) -> None:
    with pytest.raises(CrossTenantAccessError):
        store.get(API_KEYS["key-acme-ops"], "loan:B-200")


def test_store_rejects_overwriting_another_tenants_record(store: TenantScopedStore) -> None:
    with pytest.raises(CrossTenantAccessError):
        store.put(API_KEYS["key-acme-ops"], "loan:B-200", {"status": "disbursed"})
