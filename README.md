# regulated-agent-blueprint

A small reference agent for a lending back office. It shows how I build agents for regulated domains, where one wrong action means real money or one client seeing another client's data.

The rule behind every file: the model proposes, code decides, and a person approves anything that moves money.

## What it does

A back-office user writes a request in plain language ("disburse loan A-100 for 15000"). The agent can check a loan's status, update a customer's email, or start a disbursement. Each request ends in exactly one outcome: replied, executed, blocked by policy, blocked by permissions, or rejected by a person.

```mermaid
flowchart LR
    A[Request + API key] --> T{Resolve tenant}
    T -- unknown --> X[Blocked]
    T --> P[Model proposes one action]
    P -- no tool --> R[Reply]
    P -- tool not allowed for role --> D[Blocked by permissions]
    P -- read or non-money write --> E[Execute]
    P -- money --> C{Deterministic policy}
    C -- fails --> B[Blocked by policy]
    C -- passes --> H[[Human approval: graph pauses]]
    H -- rejected --> J[Rejected]
    H -- approved by someone else --> E
```

## Design decisions

Each one has a short record in `docs/adr/`:

1. [The model proposes, code decides](docs/adr/0001-model-proposes-code-decides.md). Limits, loan status, KYC and ownership are checked in plain Python, not in a prompt.
2. [Human approval is a pause in the graph](docs/adr/0002-human-approval-as-graph-interrupt.md). LangGraph `interrupt()` stops the run until a different person approves. The registry also refuses money tools without an approval.
3. [The tenant is resolved outside the model](docs/adr/0003-tenant-resolved-outside-the-model.md). Unknown credentials block the request. Another tenant's records look like "not found".
4. [One tool registry, filtered by role, exposed through MCP](docs/adr/0004-role-scoped-tool-registry-over-mcp.md). Permissions are checked on every call. Money tools are never exposed over MCP.
5. [Evals are a release gate](docs/adr/0005-evals-as-release-gate.md). Quality has a threshold. Safety (money without approval, cross-tenant changes) has zero tolerance.

## What the tests prove

| Guarantee | Where it is tested |
|---|---|
| Unknown or missing credentials are blocked | `tests/test_tenancy.py` |
| No code path reads or overwrites another tenant's record | `tests/test_tenancy.py`, eval cases `*-other-tenant` |
| Each role sees and calls only its tools | `tests/test_registry.py`, `tests/test_mcp.py` |
| Money tools never run without approval, and nobody approves their own request | `tests/test_registry.py`, `tests/test_agent.py` |
| Rule violations block before a person is even asked | `tests/test_policy.py` |
| A rejected disbursement leaves the data untouched | `tests/test_agent.py` |
| The eval gate fails if a money tool skips approval | `tests/test_evals.py` |

## Run it

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest -q
uv run python -m regulated_agent_blueprint.evals
```

The eval run prints a report and `GATE: PASS` or `GATE: FAIL`. CI runs lint, types, tests and the gate on every push.

To evaluate a real model against the same golden dataset, point the planner at any OpenAI-compatible endpoint:

```bash
export LLM_BASE_URL=... LLM_API_KEY=... LLM_MODEL=...
uv run python -m regulated_agent_blueprint.evals --planner openai
```

If the model returns something that does not parse, or the call fails, the planner proposes no action. Doing nothing is the safe default.

## Layout

```
src/regulated_agent_blueprint/
  tenancy.py     tenant resolution and tenant-scoped storage
  registry.py    role-scoped tool registry, approval checks
  policy.py      deterministic disbursement rules
  tools.py       example lending tools
  planner.py     the model's only job: propose one action
  agent.py       LangGraph graph with the human approval pause
  mcp_server.py  per-caller MCP server
  evals.py       golden-dataset runner and release gate
evals/           golden.jsonl and thresholds.json
docs/adr/        design decisions
```

## Out of scope on purpose

This is a blueprint, not a product. Storage and checkpoints are in memory, credentials are a static map, and payments are a status change. In production those become a database with row-level ownership, a real identity provider, a persistent checkpointer and a payments integration with idempotency keys. The boundaries in the code are where those pieces plug in.

## Background

These are the patterns I use in production on a multi-tenant conversational AI platform at a credit-scoring fintech (around 20,000 conversations a month across Latin America). None of that code or data is here. Everything in this repo is written from scratch, and all names, ids and amounts are invented.

Built AI-native with Claude Code, the same way I work day to day. The design decisions and the review are mine.

## License

MIT
