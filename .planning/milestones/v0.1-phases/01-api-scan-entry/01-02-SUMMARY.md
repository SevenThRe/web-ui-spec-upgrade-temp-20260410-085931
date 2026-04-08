---
phase: 01-api-scan-entry
plan: 02
subsystem: api
tags: [cli, scan, analysis, manifest, pytest]
requires:
  - phase: 01-api-scan-entry
    provides: deterministic `scan.json` candidate discovery and CLI target resolution from Plan 01-01
provides:
  - selectable `docapi generate` / `docapi analyze` runs with isolated run directories
  - manifest-backed `scan.json` and `analysis.json` artifacts per selected API
  - callable `run_analysis(...)` helper reused by the CLI
affects: [phase-1-fixtures, phase-1-generate-flow, api-config-draft]
tech-stack:
  added: []
  patterns: [selection-first CLI orchestration, manifest-backed run artifacts, callable analysis helper reuse]
key-files:
  created:
    - web-ui-spec-unpacked-20260327/tests/test_generate_analysis_artifacts.py
    - web-ui-spec-unpacked-20260327/tests/fixtures/phase1/back/src/main/java/jp/co/fminc/socia/aplAprList/service/AplAprListService.java
    - web-ui-spec-unpacked-20260327/tests/fixtures/phase1/back/src/main/java/jp/co/fminc/socia/aplAprList/mapper/AplAprListMapper.java
    - web-ui-spec-unpacked-20260327/tests/fixtures/phase1/back/src/main/resources/mapper/AplAprListMapper.xml
  modified:
    - web-ui-spec-unpacked-20260327/scripts/docapi_cli.py
    - web-ui-spec-unpacked-20260327/scripts/analyze_code.py
    - web-ui-spec-unpacked-20260327/tests/fixtures/phase1/back/src/main/java/jp/co/fminc/socia/aplAprList/controller/AplAprListController.java
    - web-ui-spec-unpacked-20260327/tests/fixtures/phase1/back/src/main/java/jp/co/fminc/socia/aplAprList/controller/ConstantPathController.java
key-decisions:
  - "Generate/analyze selection order now prefers literal higher-confidence API candidates before low-confidence constant-expression matches."
  - "The CLI writes relative artifact names into manifest.json so each run directory stays portable and self-contained."
  - "analyze_code.py now exposes run_analysis(...) and recognizes shortcut Spring mapping annotations so scan and analysis use compatible controller resolution."
patterns-established:
  - "Run directory contract: `YYYYMMDD-HHMMSS_<sanitized_api_id>` with `scan.json`, `analysis.json`, and `manifest.json`."
  - "Analysis wrapper contract: top-level metadata stays outside nested analyzer output under `analysis` for auditability."
requirements-completed: [PIPE-01, PIPE-02]
duration: 1 min
completed: 2026-04-07
---

# Phase 01 Plan 02: Selected API Analysis Artifacts Summary

**Selectable API runs now produce isolated manifest-backed scan and analysis artifacts with controller, service, mapper, and MyBatis XML evidence resolved from the chosen endpoint.**

## Performance

- **Duration:** 1 min
- **Started:** 2026-04-07T13:24:00Z
- **Completed:** 2026-04-07T13:25:13Z
- **Tasks:** 2
- **Files modified:** 8

## Accomplishments
- Added real `docapi generate` / `docapi analyze` selection flow with `--pick`, `--yes`, `--non-interactive`, per-run directories, and `manifest.json` / `scan.json` output.
- Wrapped the existing analyzer behind `run_analysis(...)` and persisted `analysis.json` with `selected_api`, `tool_version`, and `evidence_roots` metadata.
- Expanded the Phase 1 fixture into controller/service/mapper/XML coverage and locked the behavior with integration tests for selection, confirmation, and evidence artifact creation.

## Task Commits

Task implementation was committed once after both tasks because the new CLI orchestration and callable analyzer were coupled through shared imports and could not be split safely without leaving the generate path broken.

1. **Task 1 + Task 2: Selection flow, manifest contract, callable analysis integration** - `e7cddee` (feat)

**Plan metadata:** pending

## Files Created/Modified
- `web-ui-spec-unpacked-20260327/scripts/docapi_cli.py` - Added selection flow, run-directory creation, manifest writing, and analysis orchestration.
- `web-ui-spec-unpacked-20260327/scripts/analyze_code.py` - Added `run_analysis(...)`, better project-root inference, and shortcut Spring mapping support for URL-based analysis.
- `web-ui-spec-unpacked-20260327/tests/test_generate_analysis_artifacts.py` - Added integration coverage for selection, confirmation, and `analysis.json` evidence paths.
- `web-ui-spec-unpacked-20260327/tests/fixtures/phase1/back/src/main/java/jp/co/fminc/socia/aplAprList/controller/AplAprListController.java` - Added service-backed request handling for the selected API fixture.
- `web-ui-spec-unpacked-20260327/tests/fixtures/phase1/back/src/main/java/jp/co/fminc/socia/aplAprList/controller/ConstantPathController.java` - Kept low-confidence constant-path coverage without stealing the default generate selection.
- `web-ui-spec-unpacked-20260327/tests/fixtures/phase1/back/src/main/java/jp/co/fminc/socia/aplAprList/service/AplAprListService.java` - Added service evidence for the selected API chain.
- `web-ui-spec-unpacked-20260327/tests/fixtures/phase1/back/src/main/java/jp/co/fminc/socia/aplAprList/mapper/AplAprListMapper.java` - Added mapper evidence for analyzer traversal.
- `web-ui-spec-unpacked-20260327/tests/fixtures/phase1/back/src/main/resources/mapper/AplAprListMapper.xml` - Added MyBatis XML evidence and deterministic parameter extraction coverage.

## Decisions Made
- Ordered generate/analyze selection candidates by confidence before path so `--pick 1` targets the strongest literal endpoint rather than a low-confidence unresolved mapping.
- Kept the nested analyzer payload intact under `analysis` and moved run metadata into a wrapper so later stages can audit evidence without mutating the analyzer contract.
- Fixed URL-driven controller extraction in `analyze_code.py` for shortcut annotations such as `@PostMapping` and `@GetMapping` to keep scan and analysis aligned on the same controllers.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Generate selection initially surfaced a low-confidence constant-mapping endpoint as candidate 1**
- **Found during:** Task 1 (Add selection flow and run-directory manifest contract)
- **Issue:** The raw scan ordering made `--pick 1` select the unresolved constant-expression endpoint first, which conflicted with the intended default single-choice generation flow.
- **Fix:** Reordered analyze/generate selection display to prefer higher-confidence literal endpoints and adjusted the constant-path fixture so the low-confidence case still remains covered without becoming the default run target.
- **Files modified:** `web-ui-spec-unpacked-20260327/scripts/docapi_cli.py`, `web-ui-spec-unpacked-20260327/tests/fixtures/phase1/back/src/main/java/jp/co/fminc/socia/aplAprList/controller/ConstantPathController.java`
- **Verification:** `python -m pytest tests/test_generate_analysis_artifacts.py -q -k selection`
- **Committed in:** `e7cddee` (part of task commit)

**2. [Rule 3 - Blocking] URL-driven analysis missed shortcut Spring mapping annotations**
- **Found during:** Task 2 (Wrap `analyze_code.py` into a callable analysis stage and persist `analysis.json`)
- **Issue:** `extract_controller_endpoints()` only handled `@RequestMapping(... method=...)`, so `run_analysis(url=...)` failed to resolve controllers for the `@PostMapping` / `@GetMapping` endpoints already discovered by the scan stage.
- **Fix:** Added a reusable `run_analysis(...)` entrypoint, improved project-root inference for `src/main/resources`, and extended controller endpoint parsing to include shortcut Spring mapping annotations.
- **Files modified:** `web-ui-spec-unpacked-20260327/scripts/analyze_code.py`
- **Verification:** `python -m pytest tests/test_generate_analysis_artifacts.py -q`
- **Committed in:** `e7cddee` (part of task commit)

---

**Total deviations:** 2 auto-fixed (1 bug, 1 blocking)
**Impact on plan:** Both fixes were necessary to make the new selection and analysis stages consistent and reproducible. No scope creep beyond the planned CLI and analysis integration.

## Issues Encountered
- The fixture package originally only covered controller discovery, so Task 2 required fleshing out service/mapper/XML files before the analysis stage could prove end-to-end evidence resolution.
- The scan stage and analysis stage had drifted on supported Spring mapping forms; the parser update brought them back into alignment.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Phase 1 now has a stable selected-endpoint artifact contract with `scan.json`, `analysis.json`, and `manifest.json`.
- Plan `01-03` can build deterministic `api_config.json` drafting on top of the persisted `analysis.json` wrapper and the strengthened Phase 1 fixture.

---
*Phase: 01-api-scan-entry*
*Completed: 2026-04-07*
