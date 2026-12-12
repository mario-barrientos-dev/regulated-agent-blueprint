# 4. One tool registry, filtered by role, exposed through MCP

Status: accepted

## Context

When every agent can see every tool, two things go wrong: permissions get enforced in prompts, and tool selection gets worse as the list grows.

## Decision

All tools live in one `ToolRegistry`. Each tool declares the roles that may use it and whether it moves money. The registry checks the role on every call, not only when listing. The same registry is exposed over MCP with a server built per caller, so an MCP client can only list and call what its role allows. Money-moving tools are never exposed over MCP; they only run inside the graph, after policy checks and approval.

## Consequences

- Permissions live in one place and are enforced in code.
- Each agent sees fewer tools, which in practice means fewer wrong picks.
- Unknown and forbidden tools give the same error, so a caller cannot probe what exists.
