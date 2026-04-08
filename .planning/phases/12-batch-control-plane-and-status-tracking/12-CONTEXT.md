# Phase 12: Batch control plane and status tracking - Context

**Gathered:** 2026-04-08
**Status:** Ready for planning

<domain>
## Phase Boundary

Add a batch control-plane layer that turns the existing planner, executor state, and run-local artifacts into one durable shared status view. The phase should stay in the repo-local `docapi-batch-runner` layer and make multi-target batch work inspectable without opening each run directory by hand.

</domain>

<decisions>
## Implementation Decisions

### Control-plane scope
- The control plane should be an additive layer over existing `batch-plan.json`, `batch-execution-state.json`, `manifest.json`, `review_findings.json`, and `repair_report.json`.
- Do not replace the executor state contract introduced in Phase 9; derive from it.
- Prefer a separate machine-readable `batch-control-plane.json` rather than overloading batch summary output.

### Stage model
- Track stage-by-stage status per target, not just one aggregate status.
- Initial stages should be inferred from current artifacts: planning, execution, workbook validation, approval gate, postcheck gate, review, repair, and summary readiness.
- Stage status must distinguish between `not_started`, `ready`, `running`, `passed`, `review`, `failed`, and `missing` where appropriate.

### Operator surface
- Provide a repo-local script that can refresh the control-plane JSON from current artifacts and render a compact text summary.
- Keep the first version CLI/script-based; no UI or daemon.
- The output should help Phase 13 assign stage ownership without redesigning the artifact model.

### Claude's Discretion
- Exact naming of stage keys in the control-plane JSON
- Whether summary readiness is a dedicated stage or a derived field
- Formatting of the text-mode operator output

</decisions>

<specifics>
## Specific Ideas

- Use the existing `tmp_cli_runs/phase9` fixture-backed batch as the first real control-plane validation target.
- Include enough metadata in the control-plane output to tell operators which run directory and workbook correspond to each target.
- Make the control plane tolerate partially completed batches where some targets have no run dir yet.

</specifics>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Existing batch flow
- `skills/docapi-batch-runner/SKILL.md` — current batch operating surface
- `skills/docapi-batch-runner/scripts/plan_docapi_batch.py` — plan contract
- `skills/docapi-batch-runner/scripts/execute_docapi_batch.py` — execution state producer
- `skills/docapi-batch-runner/scripts/summarize_docapi_batch.py` — current aggregate summary output
- `skills/docapi-batch-runner/references/batch-execution-state.md` — state-file contract introduced in Phase 9

### Run-local evidence
- `web-ui-spec-unpacked-20260327/scripts/docapi_cli.py` — pipeline artifacts and statuses
- `tmp_cli_runs/phase9/batch-plan.json` — real fixture-backed plan
- `tmp_cli_runs/phase9/batch-execution-state.json` — real executor state
- `tmp_cli_runs/phase9/20260408-072855_post_api_aplaprlist_show/manifest.json` — run-local pipeline example

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `execute_docapi_batch.py` already persists per-target run dir, outcome, and stdout/stderr log paths
- `summarize_docapi_batch.py` already merges manifest and review/repair status into an overall batch summary
- `manifest.json` pipeline items already encode `approval_gate`, `postcheck_gate`, and `workbook_validation`

### Established Patterns
- Repo-local batch orchestration lives under `skills/docapi-batch-runner/`
- Machine-readable JSON artifacts are the source of truth
- Output roots may contain both run directories and non-run helper files, so control-plane scans must filter carefully

### Integration Points
- Add a new control-plane script under `skills/docapi-batch-runner/scripts/`
- Add a short contract reference under `skills/docapi-batch-runner/references/`
- Update `skills/docapi-batch-runner/SKILL.md` to include the control-plane workflow

</code_context>

<deferred>
## Deferred Ideas

- Stage owner assignment and claim/handoff semantics
- Automatic repair/review routing from control-plane output
- Promotion of control-plane commands into the primary packaged CLI

</deferred>

---

*Phase: 12-batch-control-plane-and-status-tracking*
*Context gathered: 2026-04-08*
