---
phase: 27-live-operator-app-refactor-in-the-production-routes
plan: 01
requirements-completed:
  - UX-09
completed: 2026-04-08
---

# Phase 27 Plan 01 Summary

- Rebuilt the live operator surface in `C:\Users\ISI202502\Desktop\docapi-tools\portal-web\src\pages\AppPage.tsx` around a clearer operator loop: create task, inspect queue, review task detail, then deliver or retry.
- Preserved all required production actions while refactoring the layout:
  - task creation
  - queue and history browsing
  - candidate confirmation and generation
  - failed-task retry
  - artifact download
- Demoted runtime/admin facts into a tighter supporting panel so the page no longer reads like a debug-first three-pane shell.
- Replaced placeholder input content with a real API example path and added an explicit empty-workspace state so operators are told why the submit flow is disabled when the server has not yet published a portal-visible workspace.
- Kept `/app` and `/app/tasks/:taskId` as the real production routes instead of branching the experience into another prototype surface.
