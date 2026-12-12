"""Tenant resolution and tenant-scoped data access.

The tenant is resolved from the caller's credentials in plain code, before the
model sees anything. The model never chooses or infers a tenant. If resolution
fails, the request is blocked (fail closed).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any


class TenantResolutionError(Exception):
    """Raised when a request cannot be tied to exactly one tenant."""


class CrossTenantAccessError(Exception):
    """Raised when code tries to read or write another tenant's data."""


@dataclass(frozen=True)
class TenantContext:
    tenant_id: str
    user_id: str
    role: str


def resolve_tenant(api_key: str | None, directory: Mapping[str, TenantContext]) -> TenantContext:
    """Map an API key to its tenant context, or block the request.

    Worst case is a blocked request, never a request served with the wrong tenant.
    """
    if not api_key:
        raise TenantResolutionError("missing credentials")
    context = directory.get(api_key)
    if context is None:
        raise TenantResolutionError("unknown credentials")
    return context


@dataclass
class TenantScopedStore:
    """In-memory store where every record belongs to one tenant.

    Every read and write takes the caller's TenantContext, so there is no code
    path that can return a record without checking who owns it.
    """

    _records: dict[str, dict[str, Any]] = field(default_factory=dict)

    def put(self, ctx: TenantContext, key: str, record: dict[str, Any]) -> None:
        existing = self._records.get(key)
        if existing is not None and existing["tenant_id"] != ctx.tenant_id:
            raise CrossTenantAccessError(key)
        self._records[key] = {**record, "tenant_id": ctx.tenant_id}

    def get(self, ctx: TenantContext, key: str) -> dict[str, Any]:
        record = self._records.get(key)
        if record is None:
            raise KeyError(key)
        if record["tenant_id"] != ctx.tenant_id:
            # Same error a missing key would give the caller's code path,
            # but we raise a distinct type so it shows up in logs and tests.
            raise CrossTenantAccessError(key)
        return dict(record)
