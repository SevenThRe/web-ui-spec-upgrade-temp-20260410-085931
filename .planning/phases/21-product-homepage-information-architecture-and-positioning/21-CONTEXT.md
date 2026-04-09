# Phase 21: Product homepage information architecture and positioning - Context

**Gathered:** 2026-04-08
**Status:** Ready for planning

<domain>
## Phase Boundary

Define the homepage and operator-workspace information architecture so the product has a clear public-facing narrative at `/` and a distinct task-oriented workspace at `/app`.

</domain>

<decisions>
## Implementation Decisions

### Route responsibilities
- `/` is the product homepage and must explain what DocAPI is, who it serves, and why it exists.
- `/app` is the operator workspace and must focus on active workflow tasks, review state, and evidence routing.
- The homepage may preview workflow structure, but it must not impersonate a dashboard.

### Positioning stance
- Lead with DocAPI as a local-first document orchestration product that turns real enterprise code into reviewable Excel design workbooks.
- Avoid internal jargon, backend package names, and mock-looking vanity metrics in the homepage framing.
- Use the Phase 20 product contract as the source of truth for workflow vocabulary and operator boundaries.

### Deliverable shape
- Phase 21 should create a durable IA and positioning contract under `docs/`.
- It should also add explicit requirement mapping for the appended product-surface phases so they are no longer tracked as `TBD`.
- Implementation of the visual homepage and operator workspace belongs to later phases, but this phase may define the route split and content model they must follow.

### Claude's Discretion
- Exact document structure for the IA contract
- Exact UX requirement IDs and wording for Phases 21-25
- Whether supporting planning files need small state/summary adjustments for traceability

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- The repo already has canonical product/workflow documentation in `docs/ai-team-product-spec.md`.
- `.planning/ROADMAP.md` already defines the intended goals and success criteria for Phases 21-25.
- There is no existing frontend application tree in this repository, so the first product-surface implementation will need to introduce a self-contained surface deliberately.

### Established Patterns
- Product-thread corrections are being documented under `docs/` first, then reflected into planning files.
- Durable markdown artifacts are treated as contractual inputs for later execution phases.
- Planning files are used as the phase traceability layer and should not leave appended phases as floating placeholders.

### Integration Points
- Phase 22 will implement the landing hero against the IA defined here.
- Phase 23 will implement the operator workspace against the route split and shared content model defined here.
- Phase 24 will normalize terminology and design-system language across the same surfaces.

</code_context>

<specifics>
## Specific Ideas

- Explain `/` and `/app` using user jobs, not just navigation labels.
- Position DocAPI around trustworthy Excel design-document delivery from real code rather than around AI novelty.
- Keep operator credibility strong by making local-first and evidence-backed workflow part of the homepage framing.

</specifics>

<deferred>
## Deferred Ideas

- Final visual art direction and animation system for the homepage hero
- Detailed operator controls and queue interactions
- Bilingual copy mechanics and final design-token catalog
- Final rollout and acceptance packaging

</deferred>
