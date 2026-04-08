---
phase: 04-template-quality-hardening
plan: 02
subsystem: api
tags: [naming, output, stability, windows, pytest]
requires:
  - phase: 04-template-quality-hardening
    provides: workbook validation artifacts and export contract
provides:
  - stable default output naming under `output/`
  - Windows-safe workbook lifecycle during export and validation
affects: [cross-machine-usage, output-discovery, repair-stability]
tech-stack:
  added: [explicit workbook close lifecycle for openpyxl objects]
  patterns: [output-path consistency, deterministic naming tests]
key-files:
  modified:
    - web-ui-spec-unpacked-20260327/scripts/generate_api_spec.py
    - web-ui-spec-unpacked-20260327/tests/test_api_output_naming.py
    - web-ui-spec-unpacked-20260327/tests/test_api_workbook_validation.py
key-decisions:
  - "Default naming continues to prefer progress-workbook mapping and otherwise resolves into the repo-root `output/` directory."
  - "Workbook objects are explicitly closed after generation and validation to keep `docapi repair` stable on Windows/Python 3.13."
patterns-established:
  - "Output path expectations are now locked by tests instead of being implicit in generator behavior."
requirements-completed: [TPL-04]
duration: 14 min
completed: 2026-04-08
---

# Phase 04 Plan 02 Summary

**Output naming behavior is now consistent with the reference-style `output/` convention, and workbook export/validation no longer crashes repair subprocesses on Windows.**

## Accomplishments
- Locked naming behavior around `build_default_output_name(...)`, `default_output_json(...)`, and `resolve_output_root(...)` through targeted tests.
- Updated workbook-related code paths to close `openpyxl` workbooks after use, eliminating the access-violation crash previously seen during `docapi repair`.
- Confirmed repaired workbooks continue to land as sidecar artifacts while published outputs still use the repo-root `output/` naming convention.

## Task Commits
1. Task 1: Hardened naming expectations and repaired workbook lifecycle handling (workspace edits, no atomic commit in this execution run)
2. Task 2: Re-ran targeted and full regression suites to confirm stable Windows subprocess behavior (workspace edits, no atomic commit in this execution run)

## Issues Encountered
- The reference workbook still triggers print-area warnings from `openpyxl`, but naming and export contracts now remain deterministic despite those warnings.

## Next Phase Readiness
- Phase 4 now closes the template-fidelity scope for v0.1 and leaves the milestone ready for audit.
