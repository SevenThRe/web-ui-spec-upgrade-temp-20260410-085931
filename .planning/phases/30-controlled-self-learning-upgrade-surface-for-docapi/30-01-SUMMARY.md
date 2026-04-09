---
phase: 30-controlled-self-learning-upgrade-surface-for-docapi
plan: 01
subsystem: api
tags: [learning, sqlite, pydantic, cli, rule-packs]
requires:
  - phase: 18-feedback-driven-hardening-work-item-automation
    provides: deterministic feedback and work-item references for learning proposals
  - phase: 19-historical-accepted-workbook-comparison
    provides: accepted-comparison gate boundaries that must stay read-only
provides:
  - governed local learning registry for writer and gate proposals
  - immutable rule-pack promotion, activation, and rollback controls
  - explicit docapi learning lifecycle commands
affects: [phase-30-02, gate, accepted-compare, feedback-work]
tech-stack:
  added: [sqlite3, pydantic, jsonschema]
  patterns: [explicit lifecycle transitions, immutable snapshot storage, family-scoped active aliases]
key-files:
  created: [scripts/learning_models.py, scripts/learning_registry.py, scripts/learning_promotions.py, schemas/learning/proposal-envelope.schema.json, schemas/learning/rule-pack-version.schema.json, tests/test_docapi_learning_cli.py]
  modified: [scripts/docapi_cli.py, tests/test_learning_rule_promotions.py]
key-decisions:
  - "Promotion writes immutable snapshots, but active aliases stay untouched until explicit activation or rollback."
  - "Integer revisions are allocated per rule-pack kind, while family/global targeting stays in alias metadata and proposal scope keys."
  - "Learning proposal payloads are validated twice: strict Pydantic models first, then checked-in Draft 2020-12 JSON Schemas."
patterns-established:
  - "Local-first learning control plane: proposal -> validate -> approve -> promote -> activate -> rollback"
  - "Active alias metadata is an explicit read model under rule-packs/*/active.json, not an implicit side effect of promotion"
requirements-completed: [QUAL-05]
duration: 56 min
completed: 2026-04-09
---

# Phase 30 Plan 01 Summary

**Governed writer and gate learning lifecycle with strict proposal validation, immutable snapshot promotion, and explicit CLI activation controls**

## Performance

- **Duration:** 56 min
- **Started:** 2026-04-09T00:11:00Z
- **Completed:** 2026-04-09T01:07:00Z
- **Tasks:** 2
- **Files modified:** 12

## Accomplishments
- Added strict `pydantic` proposal and rule-pack models plus checked-in Draft 2020-12 schemas for governed learning payloads.
- Built a local SQLite-backed learning registry with auditable lifecycle events, immutable writer/gate snapshot storage, and active alias tracking.
- Extended `docapi` with explicit `learning-*` commands and regression tests that prove promotion does not silently activate live rule packs.

## Task Commits

Each task was committed atomically:

1. **Task 1: Build the strict learning registry, immutable rule-pack storage, and lifecycle coverage** - `2502550`, `6b65c48`
2. **Task 2: Expose the learning lifecycle through deterministic docapi CLI commands** - `ff21f3c`

## Files Created/Modified

- `scripts/learning_models.py` - strict proposal and rule-pack models plus schema generation helpers
- `scripts/learning_registry.py` - local SQLite registry, proposal persistence, event logging, and active alias queries
- `scripts/learning_promotions.py` - immutable snapshot promotion, activation, rollback, and `active.json` sync
- `schemas/learning/proposal-envelope.schema.json` - checked-in Draft 2020-12 schema for proposal envelopes
- `schemas/learning/rule-pack-version.schema.json` - checked-in Draft 2020-12 schema for promoted rule-pack snapshots
- `rule-packs/writer/active.json` - bootstrap writer active alias metadata
- `rule-packs/gate/active.json` - bootstrap gate active alias metadata
- `scripts/docapi_cli.py` - `learning-submit`, `learning-list`, `learning-validate`, `learning-approve`, `learning-promote`, `learning-activate`, `learning-rollback`, and `learning-list-active`
- `tests/test_learning_rule_promotions.py` - lifecycle coverage for validation, promotion ordering, activation safety, and rollback
- `tests/test_docapi_learning_cli.py` - CLI coverage for submit, list, validate, approve, promote, activate, rollback, and help text

## Decisions Made

- Kept rule-pack storage local to `--learning-root` and defaulted it to `Path.cwd()` so the control plane stays deterministic and temp-dir friendly in tests.
- Required approval and activation as separate lifecycle steps so promotion alone cannot mutate active runtime aliases.
- Stored family/global targeting in `scope_key` metadata and `active.json` aliases instead of baking scope into the version directory layout.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Finished Wave 1 inline after the executor stopped in RED state**
- **Found during:** Task 1
- **Issue:** The delegated executor only landed the RED test commit and stopped before the implementation files were created.
- **Fix:** Continued from the RED commit in the main thread, implemented the registry/promotions modules, then completed the CLI task and verification locally.
- **Files modified:** `scripts/learning_models.py`, `scripts/learning_registry.py`, `scripts/learning_promotions.py`, `scripts/docapi_cli.py`, `tests/test_docapi_learning_cli.py`
- **Verification:** `python -m pytest tests\test_learning_rule_promotions.py tests\test_docapi_learning_cli.py tests\test_feedback_work_items.py tests\test_accepted_workbook_compare.py tests\test_docapi_cli_helpers.py -q`
- **Committed in:** `6b65c48`, `ff21f3c`

---

**Total deviations:** 1 auto-fixed (1 blocking)
**Impact on plan:** The plan landed fully. The deviation only changed who finished execution, not the Wave 1 scope or safety boundaries.

## Issues Encountered

- The first executor attempt only produced the expected RED test commit. No code or repo blocker was involved, so the remaining Wave 1 work was finished inline on the main thread.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Wave 1 is complete and Phase 30 can move to `30-02` for curated accepted-baseline family adoption and automatic family resolution.
- The new learning control plane is local-first and does not mutate runtime rule packs unless operators explicitly call `learning-activate` or `learning-rollback`.

---
*Phase: 30-controlled-self-learning-upgrade-surface-for-docapi*
*Completed: 2026-04-09*
