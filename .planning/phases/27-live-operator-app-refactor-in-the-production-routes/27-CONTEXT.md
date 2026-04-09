# Phase 27: Live operator app refactor in the production routes - Context

**Gathered:** 2026-04-08
**Status:** Ready for planning

<domain>
## Phase Boundary

Refactor the live `/app` surface in `C:\Users\ISI202502\Desktop\docapi-tools\portal-web\src\pages\AppPage.tsx` so it reads like a production operator app instead of a dense three-column tool shell, while preserving task creation, candidate review, retry, and artifact download.

</domain>

<decisions>
## Implementation Decisions

### Functional preservation
- Phase 27 must preserve all live operator flows already wired through the FastAPI portal API.
- Task creation, task selection, candidate generation, failed-task retry, and artifact download remain mandatory.
- Route ownership stays the same: `/app` and `/app/tasks/:taskId` are still the production operator routes.

### Structural direction
- The operator app should prioritize the user’s operating loop: create task, inspect queue, confirm candidates, deliver or retry.
- Admin/runtime diagnostics remain available, but they should not dominate the layout or read like the main purpose of the screen.
- The current “three equal-weight panes full of cards” direction should be replaced with clearer hierarchy and lower scan cost.

### Product language
- Copy should describe concrete objects and actions, not UI structure or internal abstractions.
- The app should read like the working side of the same product as the homepage, not a disconnected control console.
- Language toggle and runtime trust details should remain present but more restrained.

### Claude's Discretion
- Exact column layout and breakpoint behavior for the refactored operator surface
- Which runtime/admin details remain visible by default versus moved lower in the page
- Whether to extract small reusable UI components while refactoring

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `portal-web/src/pages/AppPage.tsx` already contains the full operator workflow logic and can be structurally refactored without changing the backend contract.
- `portal-web/src/lib/api.ts` and `portal-web/src/lib/types.ts` already provide the task, workspace, summary, and admin payloads needed for the live operator surface.
- The current homepage work has already established a visual direction that `/app` should align to rather than diverge from.

### Established Patterns
- Data refresh is already polling-based and summary-driven; the refactor should keep that behavior.
- The production portal uses Tailwind v4 utility styling, Framer Motion sparingly, and React route state from `react-router-dom`.
- Current operator features are all in one page component, which makes layout refactor possible without changing server behavior.

### Integration Points
- `LandingPage.tsx` should continue sending users into `/app`, so the operator app must feel like the natural continuation of the homepage story.
- Tests in `tests/test_docapi_portal.py` protect the server shell, redirects, and artifact/task APIs; UI refactor must not disturb those routes.
- Phase 28 will consolidate the shared copy and design primitives introduced during this refactor.

</code_context>

<specifics>
## Specific Ideas

- Make task creation feel like the left-hand “start a run” rail instead of just another card in a dashboard.
- Make the task list read more like a run queue and less like generic history cards.
- Make selected task detail the dominant reading surface on the page.

</specifics>

<deferred>
## Deferred Ideas

- Deeper backend API reshaping for task filters, tabs, or server-driven sections
- Multi-page operator routing beyond the current `/app` and `/app/tasks/:taskId`
- Native feedback intake surfaces that do not exist in the portal runtime yet

</deferred>
