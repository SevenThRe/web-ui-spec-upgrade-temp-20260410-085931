# Phase 26: Live product homepage implementation in the real frontend - Context

**Gathered:** 2026-04-08
**Status:** Ready for planning

<domain>
## Phase Boundary

Implement the real product homepage in `C:\Users\ISI202502\Desktop\docapi-tools\portal-web\src\...` so `/` becomes the shipped product portal surface while `/app` remains the working operator route.

</domain>

<decisions>
## Implementation Decisions

### Source of truth and anti-drift
- Phase 26 must modify the live React frontend in `docapi-tools`, not the static `product-surface/` prototype thread.
- No new parallel prototype directories or static homepage branches may be introduced during this phase.
- `/app` and `/app/tasks/:taskId` must remain functional and unchanged in route ownership while the homepage is refactored.

### Homepage product model
- The homepage must answer three things immediately: what DocAPI Server is, who it serves, and why `/` and `/app` are different surfaces.
- The live homepage should read like a premium devtools product homepage, not an admin dashboard, infographic, or half-built operator console.
- Live state should come from real summary data where available, but vanity counters, mock labels, and placeholder-looking metrics should be removed.

### Hero interaction direction
- The hero should use an interactive product-stage composition with meaningful entities and stage selection, not a looping decorative canvas or a pile of floating cards.
- Motion must stay subtle and product-like: hover, focus, and stage emphasis are acceptable; AI-looking generative canvas behavior is not.
- The visual narrative should communicate orchestration, candidate review, validation, and delivery while staying concise in copy.

### Language and visual system
- Browser/server locale remains the default language source, with Chinese and English both supported through the shipped SPA.
- Copy should be shorter, more product-facing, and less slogan-heavy than the current homepage.
- The visual direction should stay closer to refined developer-brand references than to enterprise console styling.

### Claude's Discretion
- Exact section breakdown and ordering beneath the hero
- Exact card, rail, and motion composition inside the interactive hero stage
- Minor README and planning metadata updates needed to keep the live-product direction coherent

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `portal-web/src/pages/LandingPage.tsx` already owns the `/` route and fetches live summary data from `/api/portal/summary`.
- `portal-web/src/components/HeroCanvas.tsx` already provides an interactive Framer Motion stage that can be refactored instead of replaced with a separate visual system.
- `portal-web/src/lib/i18n.ts` already centralizes bilingual copy and browser-language defaults for the portal SPA.

### Established Patterns
- The live frontend uses React, Vite, Tailwind v4, and Framer Motion for interaction and layout.
- The backend portal API already returns `ui_language`, `locale`, `access_urls`, workspace data, and queue/doctor summary that the homepage can use directly.
- `portal-web` builds into `scripts/static/portal-ui`, so the shipped homepage must remain compatible with the existing SPA deployment path.

### Integration Points
- `portal-web/src/App.tsx` should continue routing `/` to `LandingPage` and `/app` to `AppPage`.
- `tests/test_docapi_portal.py` already verifies SPA shell delivery, locale handling, redirects, and network-bind defaults, so homepage changes must not break those contracts.
- Later phases 27-29 will build on this homepage direction for operator refactor, design-system integration, and production acceptance.

</code_context>

<specifics>
## Specific Ideas

- Keep the homepage closer to a product welcome page than to a workflow dashboard.
- Use the hero to explain the product with interactive stage entities instead of with long paragraphs.
- Replace mock-looking output emphasis with a clearer explanation of the run object, review gate, and delivered artifacts.

</specifics>

<deferred>
## Deferred Ideas

- Full operator-app redesign in `/app`
- Shared production design-system extraction beyond the homepage slice
- Prototype cleanup and final cutover documentation for the whole milestone

</deferred>
