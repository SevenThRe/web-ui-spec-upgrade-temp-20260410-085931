# Phase 14: Multi-pattern workbook validation - Context

**Gathered:** 2026-04-08
**Status:** Ready for planning

<domain>
## Phase Boundary

Add a repo-local multi-pattern workbook validation layer that keeps the existing deterministic workbook validator intact, but lets operators compare the same workbook against multiple expectation sets with structured evidence and severity-aware outcomes.

</domain>

<decisions>
## Implementation Decisions

### Validation scope
- Keep the current `web-ui-spec-unpacked-20260327/scripts/validate_api_workbook.py` contract as the baseline structural validator.
- Add a repo-local wrapper under `skills/docapi-batch-runner/` rather than expanding the packaged validator during this milestone.
- The wrapper should be able to validate either a run directory or explicit workbook/config/analysis inputs.

### Pattern model
- Support more than one pattern profile in a single run.
- Treat hard structural failures separately from review-level pattern mismatches.
- Allow built-in patterns derived from run metadata plus optional custom pattern JSON files for targeted family checks.

### Output contract
- Persist a machine-readable report that still exposes top-level `status` and `issues` so existing gate and triage logic can consume it.
- Include per-pattern results and evidence so operators can see which expectation set failed without opening Excel manually.

### Claude's Discretion
- Exact pattern profile schema
- Which built-in profile checks are strict versus advisory
- Text-mode summary formatting

</decisions>

<specifics>
## Specific Ideas

- Use the Phase 9 fixture-backed workbook as the first real validation target.
- Demonstrate a review-level mismatch with a custom pattern JSON rather than mutating the workbook.
- Demonstrate a fail-level structural issue with a minimal broken workbook fixture or generated temp workbook.

</specifics>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Existing validation path
- `web-ui-spec-unpacked-20260327/scripts/validate_api_workbook.py`
- `web-ui-spec-unpacked-20260327/tests/test_api_workbook_validation.py`
- `tmp_cli_runs/phase9/20260408-072855_post_api_aplaprlist_show/workbook_validation.json`
- `tmp_cli_runs/phase9/20260408-072855_post_api_aplaprlist_show/manifest.json`

### Batch coordination
- `.planning/phases/12-batch-control-plane-and-status-tracking/12-CONTEXT.md`
- `.planning/phases/13-stage-owned-team-workflow-execution/13-CONTEXT.md`
- `skills/docapi-batch-runner/SKILL.md`

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `validate_api_workbook.py` already distinguishes `pass`, `review`, and `fail` at the workbook level.
- run-local `manifest.json` exposes selected API metadata that can drive built-in expectation profiles.
- the batch skill already records run directories, published workbook paths, and gate artifacts.

### Established Patterns
- Repo-local operational layers belong in `skills/docapi-batch-runner/`.
- Machine-readable JSON remains the source of truth.
- Operator-facing scripts should render both text summaries and persisted JSON.

### Integration Points
- Add a repo-local validation script under `skills/docapi-batch-runner/scripts/`
- Add a short profile/reference contract under `skills/docapi-batch-runner/references/`
- Update `skills/docapi-batch-runner/SKILL.md` with the new validation flow

</code_context>

<deferred>
## Deferred Ideas

- Promoting multi-pattern validation into the packaged `docapi` CLI
- Image- or screenshot-based workbook comparison
- Cross-run historical drift scoring

</deferred>

---

*Phase: 14-multi-pattern-workbook-validation*
*Context gathered: 2026-04-08*
