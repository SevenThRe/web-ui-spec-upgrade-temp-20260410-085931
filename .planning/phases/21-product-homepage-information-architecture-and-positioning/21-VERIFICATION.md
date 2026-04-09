---
phase: 21-product-homepage-information-architecture-and-positioning
status: passed
verified_at: 2026-04-08T22:35:00+09:00
verified_by: Codex
requirements_accounted_for:
  - UX-03
evidence:
  practical:
    - "rg -n \"## Product Positioning|## Route Model|## Homepage Information Architecture|## Operator Workspace Information Architecture|## Shared Content Model|/app|local-first|dashboard\" docs/product-surface-ia.md"
    - "rg -n \"UX-03|UX-04|UX-05|UX-06|UX-07|Phase 21|Phase 22|Phase 23|Phase 24|Phase 25\" .planning/REQUIREMENTS.md .planning/ROADMAP.md"
---

# Phase 21 Verification

Phase 21 now has a canonical product-surface IA contract:

- the homepage and operator workspace are separated into `/` and `/app` with explicit responsibilities
- DocAPI is positioned in product language around local-first, reviewable Excel design-document generation rather than internal runtime jargon
- the appended product-surface phases now have explicit UX requirement ownership instead of floating as `TBD`

The resulting IA contract gives later phases a stable content model for hero design, operator-workspace layout, shared terminology, and final rollout polish.
