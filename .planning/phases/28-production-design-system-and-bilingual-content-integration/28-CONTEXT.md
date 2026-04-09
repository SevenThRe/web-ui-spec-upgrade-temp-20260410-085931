# Phase 28: Production design system and bilingual content integration - Context

**Gathered:** 2026-04-08
**Status:** Ready for planning

<domain>
## Phase Boundary

Consolidate the live homepage and operator app around one bilingual product language and one shared production visual system, replacing leftover prototype copy and page-by-page styling drift.

</domain>

<decisions>
## Implementation Decisions

### Shared system direction
- Phase 28 should align `/` and `/app` through shared visual primitives, color logic, spacing rules, and language behavior.
- The goal is not a large component library extraction for its own sake; it is to remove obvious duplication and divergence in the shipped product surfaces.
- The bilingual system should describe the same product model in both languages instead of translating page-specific wording mechanically.

### Copy correction direction
- Leftover abstract or AI-sounding homepage phrasing must be removed.
- Titles, labels, and CTAs should describe concrete product objects and actions.
- Repeated low-value sections, especially homepage tail content, should be cut or repurposed if they do not add real information.

### Claude's Discretion
- Which lightweight shared components or helpers are worth extracting now
- Whether the homepage bottom CTA should be removed entirely or converted into a more useful launch strip
- Exact bilingual wording for revised homepage and app copy

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `portal-web/src/lib/i18n.ts` already centralizes most bilingual product copy.
- Homepage and operator surface now share the same typography stack and palette, but still duplicate toggle/header patterns.
- `index.css` already defines the core theme variables used by both routes.

### Established Patterns
- The real frontend is already built from React page components rather than static HTML, so shared-system cleanup should happen in the production code directly.
- Tailwind utility styling is the primary visual expression layer, with only a thin token layer in `index.css`.
- The homepage recently improved visually but still contains copy and end-of-page sections that read like design-process leftovers rather than product language.

### Integration Points
- Phase 27 refactor output should become the operator baseline that this phase harmonizes with the homepage.
- Phase 29 acceptance should verify the final bilingual/product-system coherence and document the cutover.

</code_context>

<specifics>
## Specific Ideas

- Extract the locale toggle into a small shared component so `/` and `/app` stop drifting there.
- Replace the current homepage bottom CTA with either a useful access strip or remove it if it adds no information.
- Use the same status and section labeling logic across homepage and app.

</specifics>

<deferred>
## Deferred Ideas

- Full-blown design-token or component-library packaging beyond the current portal app
- Non-Chinese/non-English locale expansion
- Marketing/brand pages beyond the product portal and operator app

</deferred>
