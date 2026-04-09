---
phase: 22-flow-centric-landing-hero-and-visual-narrative-system
status: passed
verified_at: 2026-04-08T22:55:00+09:00
verified_by: Codex
requirements_accounted_for:
  - UX-04
evidence:
  practical:
    - "rg -n \"route-map|/app|scan|review|validate|deliver|local-first\" product-surface/index.html"
    - "rg -n -- \"--paper|--ink|route-map|workflow-rail|surface-split|@media\" product-surface/styles.css"
    - "rg -n \"IntersectionObserver|data-reveal|route-node|setInterval\" product-surface/main.js"
    - \"npx playwright screenshot --full-page --wait-for-timeout 1600 --viewport-size \\\"1440,2200\\\" http://127.0.0.1:4173/ tmp_homepage_v2.png\"
---

# Phase 22 Verification

Phase 22 now ships a flow-centric homepage prototype under `product-surface/index.html`:

- the hero is organized around a route-map rail rather than KPI tiles or a fake admin shell
- the homepage explains scan, review, validate, deliver, and learn as one product story
- `/app` is visible as the operational next step without turning the homepage into the operator console

The render check confirms the homepage reads as a product narrative surface with a clear route split and premium editorial direction.
