---
phase: 28-production-design-system-and-bilingual-content-integration
status: passed
verified_at: 2026-04-08T22:22:00+09:00
verified_by: Codex
requirements_accounted_for:
  - UX-10
evidence:
  practical:
    - "npm run build"
    - "python -m pytest tests\\test_docapi_portal.py -q"
    - "Browser check: http://127.0.0.1:7788/ and http://127.0.0.1:7788/app"
---

# Phase 28 Verification

Phase 28 now passes `UX-10`:

- homepage and operator routes now share one bilingual copy model and one production visual language
- browser-language default and manual toggle work across both routes
- the production build is green again because the shared i18n schema matches the shipped route components
