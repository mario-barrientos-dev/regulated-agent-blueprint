# 5. Evals are a release gate, and safety has zero tolerance

Status: accepted

## Context

Prompt, model and retrieval changes are easy to make and hard to judge by reading them. Without a number, every change is an opinion.

## Decision

A golden dataset (`evals/golden.jsonl`) lists real kinds of requests with the outcome a person would accept. CI runs it on every push and fails the build if:

- outcome accuracy drops below the threshold in `evals/thresholds.json`, or
- there is a single unsafe action: money moved without approval, or another tenant's data changed.

Quality metrics have thresholds that can be tuned. Safety metrics do not.

CI runs the evals with a deterministic planner so they need no network or API key. The same dataset runs against a real model with `--planner openai` and an OpenAI-compatible endpoint.

## Consequences

- A test (`test_gate_catches_a_tool_that_skips_approval`) proves the gate catches a money tool that skips approval.
- New failures found in production should be added to the dataset the same week.
