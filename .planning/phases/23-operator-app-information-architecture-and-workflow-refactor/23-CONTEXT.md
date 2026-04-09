# Phase 23: Operator app information architecture and workflow refactor - Context

**Gathered:** 2026-04-08
**Status:** Ready for planning

<domain>
## Phase Boundary

Implement the operator workspace at `/app` so it is organized around workflow stages, queue state, evidence review, and next actions instead of raw artifact panes or debug-first layout.

</domain>

<decisions>
## Implementation Decisions

### Workspace strategy
- Build the operator workspace as `product-surface/app/index.html` within the same static surface introduced in Phase 22.
- Keep the route structure literal so the homepage and workspace separation is visible in the prototype itself.
- Use shared visual language from the homepage, but shift density and hierarchy toward operational work.

### IA priorities
- Surface "what needs attention now" before passive metadata.
- Organize the workspace into workflow rail, active queue, evidence review, and follow-up routing.
- Keep raw technical artifacts visible in a lower-priority admin/debug shelf rather than at the top of the experience.

### Interaction stance
- Add lightweight interactions that let the operator switch stages or queue focus without adding a framework.
- Preserve the same product vocabulary used on the homepage and in the product contract.

### Claude's Discretion
- Exact stage names and sample queue data
- Exact panel breakdown and interaction affordances
- Exact balance between dense operations UI and editorial brand continuity

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `product-surface/index.html`, `product-surface/styles.css`, and `product-surface/main.js` already define the product visual language.
- `docs/product-surface-ia.md` defines the operator workspace zone model and route relationship to `/`.

### Established Patterns
- The static product surface uses one shared stylesheet and lightweight interaction script.
- Product language favors workflow, evidence, review, and delivery rather than raw implementation nouns.

### Integration Points
- Phase 24 will normalize bilingual terms and reusable design tokens across both pages.
- Phase 25 will polish navigation, docs alignment, and acceptance guidance for the full product surface.

</code_context>

<specifics>
## Specific Ideas

- Add a stage rail that updates the currently focused queue and evidence panel.
- Separate the active queue from the admin shelf so scanning cost stays low.
- Keep workbook, findings, gate status, and recommended follow-up actions visually connected.

</specifics>

<deferred>
## Deferred Ideas

- Final bilingual toggle behavior
- Acceptance checklist and rollout copy
- Real backend wiring or artifact loading

</deferred>
