# Phase 29: Production acceptance, cutover, and removal of prototype drift - Context

**Gathered:** 2026-04-08
**Status:** Ready for planning

<domain>
## Phase Boundary

Finish the live frontend track by validating the production routes, capturing phase summaries/verification evidence, and updating docs/state so the real SPA is the authoritative product surface rather than the earlier prototype thread.

</domain>

<decisions>
## Implementation Decisions

### Acceptance direction
- Phase 29 should prove the live product surface is buildable, testable, and visually coherent enough to serve as the current product baseline.
- Acceptance should be based on the real `docapi-tools` routes and generated SPA bundle, not on the static `product-surface/` prototype.
- Verification evidence should include build/test commands and a browser-level sanity check of `/` and `/app`.

### Prototype-drift correction
- The prototype thread remains useful as a reference artifact, but it must stop reading like the current implementation target.
- Planning docs, progress logs, and handoff notes should explicitly point future work at the real frontend.
- If Phase 26 can be truthfully closed after the homepage/copy work, it should be closed here rather than left hanging.

### Claude's Discretion
- Whether to close Phase 26 alongside 27-29 for milestone consistency
- Exact wording for progress/handoff updates that clarify prototype-vs-production ownership
- Which screenshots or browser-level checks are worth keeping as evidence

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `README.md` in `docapi-tools` already describes the product and route split, and can be updated to match the shipped frontend more closely.
- `harness/progress.md` and `harness/session-handoff.md` are the canonical restart log for the planning repo.
- The portal server already serves the built SPA from `scripts/static/portal-ui`.

### Established Patterns
- Completed phases are expected to leave `SUMMARY` and `VERIFICATION` artifacts in the phase directory.
- Harness logs are used as the durable session record and should include the commands actually run.
- The user has explicitly rejected continued prototype drift, so acceptance docs must emphasize the real frontend as the source of truth.

### Integration Points
- Phase 29 should close out any open state left by 26-28 and normalize roadmap/state/progress accordingly.
- Future work after 29 should be able to resume from the real product surface without consulting the prototype thread first.

</code_context>

<specifics>
## Specific Ideas

- Record one screenshot for the live homepage and one for the live operator app after the refactor settles.
- Update the README to describe the actual shipped portal behavior, not just the intended route model.
- Close the open loop around Phase 26 if homepage cleanup is complete by the end of this run.

</specifics>

<deferred>
## Deferred Ideas

- Deleting old prototype files from the planning repo if they are still useful as design references
- Full milestone closeout beyond the explicitly requested 27-29 execution window
- Broader product marketing or external-facing positioning work

</deferred>
