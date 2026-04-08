# Phase 6: Self-Update Channel - Context

**Gathered:** 2026-04-08
**Status:** Ready for planning

<domain>
## Phase Boundary

Add explicit version checking and a one-command self-update path for installed CLI users.

</domain>

<decisions>
## Implementation Decisions

- Use a small JSON release manifest instead of a bespoke update service.
- Keep update execution explicit and user-invoked through `pip install --upgrade`.

</decisions>
