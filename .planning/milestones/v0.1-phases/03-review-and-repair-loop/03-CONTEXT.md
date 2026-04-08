# Phase 3: Review and Repair Loop - Context

**Gathered:** 2026-04-08
**Status:** Ready for planning
**Source:** Autonomous continuation after Phase 2 completion

<domain>
## Phase Boundary

Phase 3 adds a concrete review stage and a safe repair stage on top of the Phase 2 pipeline.

This phase owns:
- a review command that emits machine-readable findings for generated API config and workbook outputs
- a repair command that applies safe config-level fixes based on findings
- regeneration of workbook artifacts after repair with traceable before/after outputs

This phase does not own:
- new extraction heuristics for scan/analyze
- broad template fidelity expansion beyond the specific review/repair loop
- direct uncontrolled workbook cell mutation

</domain>

<decisions>
## Implementation Decisions

### Review Output
- Review must produce structured findings on disk, not just console warnings.
- Review can build on deterministic checks already present in `api_quality_gate.py`.
- Workbook validation should be part of review evidence when a workbook exists.

### Repair Safety
- Repair must operate on `api_config.json`, not directly on `.xlsx` cells.
- Repair should be limited to an allowlist of safe config fields such as descriptions, overview text, sequence text, and processing detail prose.
- Original config and workbook state should remain traceable through backup or alternate artifacts.

### CLI Shape
- Review and repair should be exposed as explicit CLI commands rather than hidden sub-modes of `generate`.
- The main operational target is an existing run directory produced by `docapi generate`.

### Claude's Discretion
- Exact artifact names for review and repair reports.
- Exact allowlist structure for safe config-level changes.

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `web-ui-spec-unpacked-20260327/scripts/api_quality_gate.py` already generates structured issue lists.
- `web-ui-spec-unpacked-20260327/scripts/export_api_spec.py` already exports workbooks from config.
- `web-ui-spec-unpacked-20260327/scripts/provider_audit.py` already writes local audit artifacts.

### Established Patterns
- Run-directory artifacts are indexed through `manifest.json`.
- Deterministic JSON generation remains the source of truth and AI output is advisory/auditable.

### Integration Points
- `web-ui-spec-unpacked-20260327/scripts/docapi_cli.py` is the correct place for new `review` and `repair` commands.
- `api_quality_gate.py` and a new API workbook validator should feed review findings.

</code_context>

<specifics>
## Specific Ideas

- Review should accept `--run-dir` and discover `api_config.json`, `analysis.json`, and `api_spec.xlsx` from there.
- Repair should emit both a repair report and a regenerated workbook artifact so changed outputs are traceable.

</specifics>

<deferred>
## Deferred Ideas

- Free-form model-authored repair of arbitrary config sections
- Multi-run batch repair orchestration

</deferred>
