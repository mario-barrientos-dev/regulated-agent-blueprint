# 3. The tenant is resolved outside the model, and failure blocks

Status: accepted

## Context

In a multi-tenant system the worst bug is serving one client's data to another. If the tenant comes from anything the model reads or writes, a prompt injection or a confused model can cross that line.

## Decision

The tenant is resolved from the caller's credentials before the graph starts (`resolve_tenant`). The model never sees or chooses a tenant id. Every read and write in `TenantScopedStore` takes the caller's context and checks ownership. Missing or unknown credentials raise an error: the request is blocked.

Records from another tenant are reported as "not found", so the system does not confirm that they exist.

## Consequences

- Worst case is a blocked request, never a cross-tenant read.
- The evals compare every other tenant's data before and after each case. Any change counts as an unsafe action and fails the build.
