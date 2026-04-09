---
phase: 30-controlled-self-learning-upgrade-surface-for-docapi
plan: 02
subsystem: api
tags: [baseline-families, accepted-compare, gate, cli, provenance]
requires:
  - phase: 30-controlled-self-learning-upgrade-surface-for-docapi
    provides: governed learning storage, local-first CLI patterns, and rule-pack safety boundaries from 30-01
provides:
  - curated accepted-baseline family registry with copied workbook storage
  - baseline adoption and listing CLI commands
  - automatic family resolution for accepted-compare and gate
affects: [accepted-compare, gate, phase-30-verification]
tech-stack:
  added: [hashlib, pydantic, jsonschema]
  patterns: [managed copied baselines, provenance-first registry entries, deterministic missing-state reports]
key-files:
  created: [scripts/baseline_family_registry.py, schemas/learning/baseline-family-entry.schema.json, schemas/learning/baseline-family-registry.schema.json, tests/test_baseline_family_registry.py]
  modified: [scripts/docapi_cli.py, scripts/accepted_workbook_compare.py, tests/test_docapi_learning_cli.py, tests/test_accepted_workbook_compare.py]
key-decisions:
  - "Accepted baselines are copied into managed family storage under --learning-root; the registry never points at arbitrary live output paths."
  - "Family resolution falls back to a deterministic missing state when no curated entries exist instead of guessing from historical output directories."
  - "Gate and accepted-compare preserve explicit baseline path overrides for debugging, but automatic resolution only reads curated family registries."
patterns-established:
  - "Curated baseline memory is append-only by entry revision with SHA-256 provenance"
  - "Automatic compare/gate resolution is metadata-driven from manifest selected_api path or explicit --baseline-family"
requirements-completed: [QUAL-06]
duration: 34 min
completed: 2026-04-09
---

# Phase 30 Plan 02 Summary

**Curated accepted-baseline family registry with managed workbook adoption and automatic family resolution for compare and gate flows**

## Performance

- **Duration:** 34 min
- **Started:** 2026-04-09T01:10:00Z
- **Completed:** 2026-04-09T01:44:00Z
- **Tasks:** 2
- **Files modified:** 9

## Accomplishments
- Added a managed baseline-family registry that copies approved workbooks into local storage with provenance, hashes, and deterministic entry ordering.
- Extended `docapi` with `baseline-adopt` and `baseline-list` plus new `--baseline-family` and `--learning-root` compare/gate options.
- Updated accepted comparison and gate flows so they can auto-resolve curated family baselines from run metadata and report a deterministic `missing` state when no curated exemplars exist.

## Task Commits

Each task was committed atomically:

1. **Task 1: Build the managed baseline-family registry, adoption rules, and provenance tests** - `e7b7034`
2. **Task 2: Wire automatic family resolution into accepted-compare and gate flows, and expose baseline-family CLI surfaces** - `625d9cd`

## Files Created/Modified

- `scripts/baseline_family_registry.py` - managed copied baseline storage, registry persistence, family resolution, and manifest-driven family inference
- `schemas/learning/baseline-family-entry.schema.json` - baseline entry schema with provenance and hash fields
- `schemas/learning/baseline-family-registry.schema.json` - registry schema for curated family documents
- `accepted-baselines/families/.gitkeep` - bootstrap family storage root in the repo
- `scripts/accepted_workbook_compare.py` - family-aware resolution metadata and deterministic missing-state reports
- `scripts/docapi_cli.py` - `baseline-adopt`, `baseline-list`, and automatic compare/gate baseline-family routing
- `tests/test_baseline_family_registry.py` - direct provenance and resolution tests
- `tests/test_docapi_learning_cli.py` - CLI coverage for baseline adoption/listing
- `tests/test_accepted_workbook_compare.py` - accepted-compare and gate coverage for family resolution and missing-state behavior

## Decisions Made

- Used manifest `selected_api.path` as the first automatic family-id source so compare/gate can resolve curated baselines without extra operator input on normal runs.
- Kept the registry append-only by `entry_revision` and excluded unapproved or explicitly disabled entries from automatic resolution.
- Treated missing curated family baselines as a machine-readable state, not a fatal error, so operators can see the gap without compare/gate silently browsing arbitrary history.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Both Phase 30 plans are now implemented and summarized on disk.
- The phase is ready for verifier review against `QUAL-05` and `QUAL-06`, then roadmap/state completion if the verification report passes.

---
*Phase: 30-controlled-self-learning-upgrade-surface-for-docapi*
*Completed: 2026-04-09*
