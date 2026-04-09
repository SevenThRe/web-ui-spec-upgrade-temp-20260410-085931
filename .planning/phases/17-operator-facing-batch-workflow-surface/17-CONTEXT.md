# Phase 17: Operator-facing batch workflow surface - Context

**Gathered:** 2026-04-08
**Status:** Ready for planning

<domain>
## Phase Boundary

Promote the existing batch planner, executor, control-plane, and owner-routing capabilities into the main `docapi` operator surface so batch work no longer depends on direct repo-local helper script invocation.

</domain>

<decisions>
## Implementation Decisions

### Surface strategy
- Keep the durable JSON artifacts and underlying helper scripts.
- Promote the operator-facing entrypoint into `scripts/docapi_cli.py`.
- Prefer thin command-surface promotion over rewriting the batch runtime.

### Artifact contract
- Preserve `batch-plan.json`, `batch-execution-state.json`, `batch-control-plane.json`, and `batch-stage-workflow.json`.
- Keep repo-root `scripts/docapi.py` as the execution root behind generated batch commands.

### Claude's Discretion
- Exact command naming for the batch operator surface
- Whether batch summary should join the promoted CLI in the same phase

</decisions>

<specifics>
## Specific Ideas

- `docapi batch-plan`
- `docapi batch-execute`
- `docapi batch-status`
- `docapi batch-route`
- `docapi batch-summary`

</specifics>

<deferred>
## Deferred Ideas

- Browser-first batch console
- Portal-native batch control surface

</deferred>
