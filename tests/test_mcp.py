import asyncio

from regulated_agent_blueprint.demo import API_KEYS
from regulated_agent_blueprint.mcp_server import build_mcp_server
from regulated_agent_blueprint.tenancy import TenantScopedStore
from regulated_agent_blueprint.tools import build_registry


def _names(store: TenantScopedStore, key: str) -> set[str]:
    server = build_mcp_server(build_registry(store), API_KEYS[key])
    return {t.name for t in asyncio.run(server.list_tools())}


def test_money_tools_are_never_exposed_over_mcp(store: TenantScopedStore) -> None:
    assert "disburse_loan" not in _names(store, "key-acme-ops")


def test_mcp_exposes_only_the_roles_tools(store: TenantScopedStore) -> None:
    assert _names(store, "key-acme-analyst") == {"get_loan_status"}
    assert _names(store, "key-acme-support") == {"get_loan_status", "update_contact_email"}
