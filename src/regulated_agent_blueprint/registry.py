"""Role-scoped tool registry.

Each tool declares which roles may use it and whether it moves money. The
registry checks permissions before every call. Money-moving tools refuse to run
without an approval record, so neither the model nor a direct caller can skip
the human step.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from regulated_agent_blueprint.tenancy import TenantContext

ToolFn = Callable[[TenantContext, dict[str, Any]], dict[str, Any]]


class ToolPermissionError(Exception):
    """The caller's role is not allowed to use this tool."""


class ApprovalRequiredError(Exception):
    """A money-moving tool was called without a human approval."""


@dataclass(frozen=True)
class Approval:
    approver_id: str
    action_id: str


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    fn: ToolFn
    roles: frozenset[str]
    moves_money: bool = False


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"duplicate tool: {tool.name}")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool:
        return self._tools[name]

    def tools_for(self, role: str) -> list[Tool]:
        """Tools a role can see. Fewer tools per agent also means fewer wrong picks."""
        return [t for t in self._tools.values() if role in t.roles]

    def call(
        self,
        ctx: TenantContext,
        name: str,
        args: dict[str, Any],
        approval: Approval | None = None,
    ) -> dict[str, Any]:
        tool = self._tools.get(name)
        if tool is None or ctx.role not in tool.roles:
            # Unknown and forbidden look the same to the caller on purpose.
            raise ToolPermissionError(name)
        if tool.moves_money and approval is None:
            raise ApprovalRequiredError(name)
        if approval is not None and approval.approver_id == ctx.user_id:
            raise ApprovalRequiredError(f"{name}: requester cannot approve their own action")
        return tool.fn(ctx, args)
