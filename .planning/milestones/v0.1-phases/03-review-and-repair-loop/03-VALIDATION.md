---
phase: 3
slug: review-and-repair-loop
status: passed
nyquist_compliant: true
wave_0_complete: true
created: 2026-04-08
---

# Phase 3 — Validation Strategy

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest |
| **Config file** | `web-ui-spec-unpacked-20260327/pyproject.toml` |
| **Quick run command** | `python -m pytest web-ui-spec-unpacked-20260327/tests/test_docapi_review_repair.py -q` |
| **Full suite command** | `python -m pytest web-ui-spec-unpacked-20260327/tests -q` |
| **Estimated runtime** | ~30 seconds |

## Sampling Rate

- After every task commit: run `python -m pytest web-ui-spec-unpacked-20260327/tests/test_docapi_review_repair.py -q`
- After every plan wave: run `python -m pytest web-ui-spec-unpacked-20260327/tests -q`

## Wave 0 Requirements

- [x] `web-ui-spec-unpacked-20260327/tests/test_docapi_review_repair.py` — review and repair CLI coverage

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Review findings are useful for real enterprise workbook inspection | REVIEW-01 | Human judgment on finding usefulness | Run `docapi review --run-dir <dir>` on a realistic API and inspect `review_findings.json` |

## Validation Sign-Off

- [x] All tasks have automated verify or Wave 0 dependencies
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** passed
