"""Expose the registry over MCP, scoped to one caller.

Each connection gets a server built for the caller's tenant and role, so a
client can only list and call the tools that role allows. Money-moving tools
are never exposed over MCP: they only run inside the agent graph, after policy
checks and a human approval.
"""

from __future__ import annotations

from typing import Any

from mcp.server.mcpserver import MCPServer

from regulated_agent_blueprint.registry import Tool, ToolRegistry
from regulated_agent_blueprint.tenancy import TenantContext


def _bind(registry: ToolRegistry, ctx: TenantContext, tool: Tool) -> Any:
    def handler(args: dict[str, Any]) -> dict[str, Any]:
        return registry.call(ctx, tool.name, args)

    handler.__name__ = tool.name
    return handler


def build_mcp_server(registry: ToolRegistry, ctx: TenantContext) -> MCPServer:
    server = MCPServer(name=f"blueprint-{ctx.tenant_id}-{ctx.role}")
    for tool in registry.tools_for(ctx.role):
        if tool.moves_money:
            continue
        server.add_tool(_bind(registry, ctx, tool), name=tool.name, description=tool.description)
    return server
