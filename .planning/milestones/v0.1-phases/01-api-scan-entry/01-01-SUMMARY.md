---
phase: 01-api-scan-entry
plan: 01
subsystem: api
tags: [cli, scan, packaging, pytest, deterministic]
requires: []
provides:
  - packaged `docapi` console entrypoint for explicit API scan targets
  - deterministic `scan.json` contract with stable candidate IDs, dedupe metadata, and warnings
  - fixture-backed pytest coverage for package/path target resolution, duplicate mappings, and confidence downgrades
affects: [local-draft-pipeline, plan-01-02, plan-01-03]
tech-stack:
  added: [setuptools editable package metadata]
  patterns: [explicit target flags, deterministic scan artifacts]
key-files:
  created:
    - web-ui-spec-unpacked-20260327/pyproject.toml
    - web-ui-spec-unpacked-20260327/scripts/__init__.py
    - web-ui-spec-unpacked-20260327/scripts/docapi_cli.py
    - web-ui-spec-unpacked-20260327/tests/test_docapi_scan.py
  modified:
    - web-ui-spec-unpacked-20260327/scripts/extract_api_inventory.py
key-decisions:
  - "Use explicit `--api` / `--package` / `--path` target modes and reject ambiguous scan invocations."
  - "Treat `HTTP method + API path` as the stable dedupe key and preserve duplicate mappings as scan warnings."
patterns-established:
  - "CLI scan output prints an operator-friendly numbered table while `scan.json` retains full machine-readable evidence."
  - "Non-literal Spring mappings remain visible with downgraded confidence instead of being silently discarded."
requirements-completed: [PIPE-01]
duration: 18 min
completed: 2026-04-07
---

# Phase 1 Plan 01: API Scan Entry Summary

**Packaged `docapi scan` now resolves explicit backend targets into stable API candidates and writes auditable `scan.json` artifacts without any AI dependency.**

## Performance

- **Duration:** 18 min
- **Started:** 2026-04-07T12:46:00Z
- **Completed:** 2026-04-07T13:03:48Z
- **Tasks:** 2
- **Files modified:** 8

## Accomplishments
- Added editable-install packaging metadata and a `docapi` console entrypoint with `scan`, `analyze`, `draft`, and `generate` subcommands.
- Extended deterministic controller scanning into structured candidates with stable IDs, dedupe keys, controller evidence, confidence labels, and warning capture.
- Added fixture-backed pytest coverage for package normalization, path-root inference, duplicate endpoint handling, and non-literal mapping confidence downgrade.

## Task Commits

Code changes were committed in one safe unit because the CLI entrypoint and deterministic scan extractor were coupled:

1. **Tasks 1-2: packaged scan CLI plus deterministic candidate extraction** - `efedb9e` (`feat`)

**Plan metadata:** included in the follow-up docs commit for summary and state tracking.

## Files Created/Modified
- `web-ui-spec-unpacked-20260327/pyproject.toml` - editable package metadata and `docapi` console entrypoint
- `web-ui-spec-unpacked-20260327/scripts/__init__.py` - packages the existing scripts directory
- `web-ui-spec-unpacked-20260327/scripts/docapi_cli.py` - argparse CLI with explicit scan target parsing and `scan.json` writing
- `web-ui-spec-unpacked-20260327/scripts/extract_api_inventory.py` - structured candidate extraction, dedupe logic, and scan artifact assembly
- `web-ui-spec-unpacked-20260327/tests/test_docapi_scan.py` - scan CLI and candidate-contract pytest coverage
- `web-ui-spec-unpacked-20260327/tests/fixtures/phase1/back/src/main/java/jp/co/fminc/socia/aplAprList/controller/AplAprListController.java` - literal mapping fixture
- `web-ui-spec-unpacked-20260327/tests/fixtures/phase1/back/src/main/java/jp/co/fminc/socia/aplAprList/controller/DuplicateAplAprListController.java` - duplicate endpoint fixture
- `web-ui-spec-unpacked-20260327/tests/fixtures/phase1/back/src/main/java/jp/co/fminc/socia/aplAprList/controller/ConstantPathController.java` - non-literal mapping fixture

## Decisions Made

- Used explicit target flags instead of positional auto-detection so phase 1 scan inputs remain low-ambiguity and scriptable.
- Kept duplicate mappings out of the default candidate list while preserving them in warnings so operator output stays concise without losing auditability.
- Downgraded non-literal mappings to `LOW` confidence rather than guessing resolved paths from constants.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Installed pytest in the active Python environment**
- **Found during:** Task 2 verification
- **Issue:** `python -m pytest` failed because `pytest` was not installed in the environment used for plan verification.
- **Fix:** Installed `pytest` with `python -m pip install pytest` and reran the required scan test file.
- **Files modified:** None
- **Verification:** `python -m pytest web-ui-spec-unpacked-20260327/tests/test_docapi_scan.py -q`
- **Committed in:** not applicable (environment-only blocker fix)

---

**Total deviations:** 1 auto-fixed (1 blocking)
**Impact on plan:** No scope creep. The blocker fix only restored the required verification path.

## Issues Encountered

- The editable install placed `docapi.exe` in the user scripts directory, which was not on `PATH`; verification temporarily prepended that directory before running `docapi scan --help`.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Phase 1 now has a stable scan-stage artifact contract and deterministic fixture coverage.
- Ready for `01-02-PLAN.md`, which can build on `scan.json` and the explicit target parsing already in place.

---
*Phase: 01-api-scan-entry*
*Completed: 2026-04-07*
