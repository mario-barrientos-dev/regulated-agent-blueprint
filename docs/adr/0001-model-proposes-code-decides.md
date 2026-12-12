# 1. The model proposes, code decides

Status: accepted

## Context

In lending, a wrong action is not a bad answer, it is money sent to the wrong place. LLMs are good at reading messy requests and bad at following hard rules every single time. A prompt that says "never disburse above the approved amount" works most of the time, and most of the time is not enough here.

## Decision

The model has one job: read the request and return a structured proposal (tool name and arguments). It never executes anything. Every rule that has a right answer (amount limits, loan status, KYC, who owns the record) lives in `policy.py` as plain Python with unit tests. The graph runs the proposal through those checks before anything happens.

## Consequences

- Rules are testable, reviewable and auditable without running a model.
- Changing a limit is a code change with a test, not a prompt tweak.
- The model can still propose something wrong. The cost of that is a blocked request, not a bad transfer.
- Some flexibility is lost: a request the rules did not anticipate gets blocked and goes to a person. That is the trade we want in this domain.
