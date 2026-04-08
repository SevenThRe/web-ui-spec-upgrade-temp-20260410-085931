---
phase: 4
slug: template-quality-hardening
status: passed
nyquist_compliant: true
wave_0_complete: true
created: 2026-04-08
---

# Phase 4 — Validation Strategy

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest |
| **Config file** | `web-ui-spec-unpacked-20260327/pyproject.toml` |
| **Quick run command** | `python -m pytest web-ui-spec-unpacked-20260327/tests/test_api_output_naming.py web-ui-spec-unpacked-20260327/tests/test_api_workbook_validation.py -q` |
| **Full suite command** | `python -m pytest web-ui-spec-unpacked-20260327/tests -q` |
| **Estimated runtime** | ~30 seconds |

## Wave 0 Requirements

- [x] `web-ui-spec-unpacked-20260327/tests/test_api_workbook_validation.py` — API workbook validation and fidelity coverage

**Approval:** passed
