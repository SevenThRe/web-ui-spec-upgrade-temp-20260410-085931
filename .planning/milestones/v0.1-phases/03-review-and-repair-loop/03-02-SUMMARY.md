---
phase: 03-review-and-repair-loop
plan: 02
subsystem: api
tags: [repair, cli, config, workbook, pytest]
requires:
  - phase: 03-review-and-repair-loop
    provides: structured review findings with repairable codes
provides:
  - `docapi repair --run-dir <dir>` config-only repair workflow
  - backup config and repaired workbook traceability artifacts
affects: [safe-repair, manifest-artifacts, rerun-operations]
tech-stack:
  added: [allowlisted config repair helper]
  patterns: [backup-before-repair, repaired workbook sidecar artifact]
key-files:
  created:
    - web-ui-spec-unpacked-20260327/scripts/repair_api_run.py
  modified:
    - web-ui-spec-unpacked-20260327/scripts/docapi_cli.py
    - web-ui-spec-unpacked-20260327/tests/test_docapi_review_repair.py
key-decisions:
  - "Repair is limited to allowlisted `api_config.json` changes and never mutates workbook cells directly."
  - "Repair keeps `api_config.before_repair.json`, `repair_report.json`, and `api_spec.repaired.xlsx` so operators can compare before and after artifacts."
patterns-established:
  - "Manifest artifact maps are updated in place so downstream tools can discover review and repair outputs from the original generate run."
requirements-completed: [REVIEW-02, REVIEW-03]
duration: 19 min
completed: 2026-04-08
---

# Phase 03 Plan 02 Summary

**`docapi repair` now applies safe config repairs from structured findings, regenerates a repaired workbook, and preserves full before/after traceability.**

## Accomplishments
- Added `repair_api_run.py` with allowlisted fixes for generic prose, missing parameter rows, and sequence/processing text.
- Extended `docapi_cli.py` with `repair --run-dir <dir>`, repaired workbook validation, and manifest artifact updates.
- Added regression coverage that proves repair creates a backup config, writes `repair_report.json`, and emits `api_spec.repaired.xlsx`.

## Task Commits
1. Task 1: Implemented config-only repair helper with backup and repaired workbook artifacts (workspace edits, no atomic commit in this execution run)
2. Task 2: Wired CLI repair flow and manifest updates with test coverage (workspace edits, no atomic commit in this execution run)

## Issues Encountered
- Windows subprocess runs on Python 3.13 were unstable until workbook handles were explicitly closed after export and validation.

## Next Phase Readiness
- Review and repair loop is stable and feeds directly into Phase 4 template hardening through `workbook_validation.json`.
