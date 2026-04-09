# Phase 18: Feedback-driven hardening work item automation - Context

**Gathered:** 2026-04-08
**Status:** Ready for planning

<domain>
## Phase Boundary

Turn classified feedback into durable writer/gate/regression work items that operators can queue, inspect, and track without rereading raw feedback JSON by hand.

</domain>

<decisions>
## Implementation Decisions

### Work item contract
- Preserve the existing feedback record and classification schemas.
- Open deterministic work items from classification output instead of mutating runtime behavior directly.
- Keep work-item tracking CLI/file-based for this phase.

### Operator surface
- Promote work-item creation and tracking into `docapi`.
- Keep portal-native feedback intake deferred.

### Claude's Discretion
- Exact work item schema and status vocabulary
- Whether status updates live in the same command family as listing

</decisions>

<specifics>
## Specific Ideas

- `docapi feedback-work <classification.json>`
- `docapi work-items`
- `docapi work-items --work-item-id <id> --set-status <status>`

</specifics>

<deferred>
## Deferred Ideas

- Portal-native work-item queue UI
- Automatic code patch generation from work items

</deferred>
