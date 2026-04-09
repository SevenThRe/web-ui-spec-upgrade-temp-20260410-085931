# Phase 25: End-to-end product polish, acceptance, and operator rollout - Context

**Gathered:** 2026-04-08
**Status:** Ready for planning

<domain>
## Phase Boundary

Polish the full product surface across `/` and `/app`, align the docs to the shipped prototype, and leave a clear acceptance/run path for future operator review.

</domain>

<decisions>
## Implementation Decisions

### Polish scope
- Use real browser verification feedback to tighten the final surface instead of treating Phase 25 as a paperwork-only pass.
- Align the repo docs with the current prototype routes and launch flow.
- Add acceptance guidance and rollout notes without pretending the prototype is wired to real backend data.

### Risk handling
- Ensure the reveal system does not hide content permanently if JS fails or if verification tools do not scroll the page.
- Keep the prototype launch path simple and explicit.

### Claude's Discretion
- Exact acceptance checklist format
- Exact README structure for the prototype
- Exact polish fixes discovered during verification

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- The homepage and operator workspace already exist under `product-surface/`.
- The IA and shared language/design-system contracts already live under `docs/`.

### Established Patterns
- The repo favors restartable docs and explicit verification evidence.
- Product surfaces remain static and lightweight in this milestone.

### Integration Points
- README and acceptance docs should point directly at the `product-surface/` launch path.
- Harness and planning continuity files should record the verification commands and the prototype routes.

</code_context>

<specifics>
## Specific Ideas

- Add a fallback reveal-complete path so non-scrolling render checks still show the full page.
- Add a root README section for the product-surface prototype.
- Add a short acceptance checklist for homepage and `/app` review.

</specifics>

<deferred>
## Deferred Ideas

- Real data binding
- Full browser-first orchestration backend
- Formal operator UAT sign-off from humans outside this session

</deferred>
