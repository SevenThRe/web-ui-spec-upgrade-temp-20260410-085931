---
phase: 7
slug: release-command-publish-flow
status: passed
nyquist_compliant: true
wave_0_complete: true
created: 2026-04-08
---

# Phase 7 — Validation Strategy

- [x] `python -m pytest web-ui-spec-unpacked-20260327/tests/test_docapi_distribution.py -q`
- [x] `python -m web-ui-spec-unpacked-20260327.scripts.docapi_cli release --output-dir tmp_docapi_release --base-url https://example.com/docapi/v0.2.0 --json`

**Approval:** passed
