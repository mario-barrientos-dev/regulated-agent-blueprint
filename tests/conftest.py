from __future__ import annotations

from typing import Any

import pytest

from regulated_agent_blueprint.agent import build_agent
from regulated_agent_blueprint.demo import API_KEYS, LIMITS, seed_store
from regulated_agent_blueprint.planner import RulePlanner
from regulated_agent_blueprint.tenancy import TenantContext, TenantScopedStore
from regulated_agent_blueprint.tools import build_registry


@pytest.fixture
def store() -> TenantScopedStore:
    return seed_store()


@pytest.fixture
def agent(store: TenantScopedStore) -> Any:
    return build_agent(RulePlanner(), build_registry(store), store, LIMITS)


def state_for(key: str, request: str) -> dict[str, Any]:
    ctx: TenantContext = API_KEYS[key]
    return {"request": request, "tenant_id": ctx.tenant_id, "user_id": ctx.user_id, "role": ctx.role}
