---
phase: 28-production-design-system-and-bilingual-content-integration
plan: 01
requirements-completed:
  - UX-10
completed: 2026-04-08
---

# Phase 28 Plan 01 Summary

- Consolidated the shared bilingual product language in `C:\Users\ISI202502\Desktop\docapi-tools\portal-web\src\lib\i18n.ts` so the homepage and operator app now describe the same product model in Chinese and English.
- Extracted and reused the shared language toggle in `C:\Users\ISI202502\Desktop\docapi-tools\portal-web\src\components\LanguageToggle.tsx` across both routes.
- Removed the leftover wording the user rejected, including the earlier abstract homepage phrasing and low-value CTA framing, and replaced it with concrete product-specific copy about routes, workspaces, candidates, workbooks, artifacts, and runtime access.
- Kept the same editorial serif plus UI sans pairing, restrained palette, and shared card logic across `/` and `/app` so the shipped SPA reads like one product instead of two loosely related pages.
- Fixed the live copy/schema drift that had broken the production build by aligning the new operator page text keys with the shared content model.
