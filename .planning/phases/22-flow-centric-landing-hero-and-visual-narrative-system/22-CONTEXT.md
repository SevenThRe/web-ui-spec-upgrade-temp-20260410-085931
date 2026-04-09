# Phase 22: Flow-centric landing hero and visual narrative system - Context

**Gathered:** 2026-04-08
**Status:** Ready for planning

<domain>
## Phase Boundary

Implement the DocAPI homepage as a flow-led product narrative that visualizes scan, review, validation, and workbook delivery without collapsing into a dashboard-like shell.

</domain>

<decisions>
## Implementation Decisions

### Surface strategy
- Introduce a self-contained static product surface under `product-surface/` because this repo does not already include a frontend application shell.
- Treat `product-surface/index.html` as the homepage route for `/`.
- Keep the surface implementation simple enough to verify locally without adding a framework or build system.

### Visual direction
- Use an editorial, transit-map-inspired visual language rather than a metric-card dashboard.
- Make the hero communicate movement through the workflow with stations, rails, and evidence-driven annotations.
- Keep the tone product-grade and enterprise-credible rather than playful or novelty-first.

### Narrative priorities
- The homepage should explain the flow from route scan to workbook delivery in one glance.
- The page must make room for trust, local-first behavior, and route separation with `/app`.
- The hero should avoid implementation jargon and mock counters.

### Claude's Discretion
- Exact color system, typography, and motion details
- Exact section breakdown within the Phase 21 IA contract
- Whether a lightweight script is needed for staged reveals and flow highlighting

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `docs/product-surface-ia.md` now defines the canonical homepage structure and route responsibilities.
- `docs/ai-team-product-spec.md` provides the underlying workflow states and operator boundaries the homepage should narrate.

### Established Patterns
- There is no frontend framework to preserve, so the product surface should be introduced as an isolated static artifact.
- The product thread is documentation-first; visual implementation should stay aligned to the IA contract rather than inventing new workflow language.

### Integration Points
- Phase 23 will add the `/app` operator workspace on top of the same static product surface.
- Phase 24 will normalize terminology and design tokens shared by this page and the operator workspace.

</code_context>

<specifics>
## Specific Ideas

- Use a workflow rail instead of KPI tiles.
- Show scan, review, validate, and deliver as visual stations with short evidence-oriented captions.
- Make the `/app` route visible in navigation and in a dedicated route-split section.

</specifics>

<deferred>
## Deferred Ideas

- Final operator workspace implementation
- Bilingual toggle behavior
- Final acceptance checklist and rollout documentation

</deferred>
