# 2. Human approval is a pause in the graph, not a flag

Status: accepted

## Context

Passing the rules is necessary but not sufficient for moving money. A person has to sign off. The usual shortcut is an `approved=True` parameter somewhere, which any caller, including the model, can set.

## Decision

Disbursements go through a `human_approval` node that calls LangGraph's `interrupt()`. The run stops and its state is checkpointed. It only continues when someone resumes it with an approval. On top of that, the registry refuses to run a money-moving tool without an `Approval` object, and refuses when the approver is the same person who made the request.

The approver sees a summary built from validated fields (tool, arguments, tenant, requester), never free text from the model.

## Consequences

- Skipping approval needs two separate bugs, one in the graph and one in the registry.
- A rejected request leaves the data untouched, and tests check that.
- Requests can wait for hours without holding a process open. In production the in-memory checkpointer would be swapped for a persistent one (Postgres, for example).
