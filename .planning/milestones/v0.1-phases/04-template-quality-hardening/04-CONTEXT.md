# Phase 4: Template Quality Hardening - Context

**Gathered:** 2026-04-08
**Status:** Ready for planning
**Source:** Autonomous continuation after Phase 3 scope analysis

<domain>
## Phase Boundary

Phase 4 hardens template fidelity and naming consistency through deterministic validation and output rules.

This phase owns:
- validation of generated API workbook structure and sheet expectations
- checks for concrete DB table references and Japanese SQL/XML formatting in workbook outputs
- output path and filename consistency, including progress-workbook naming

This phase does not own:
- new review/repair loop semantics
- redesign of the workbook generator architecture

</domain>

<decisions>
## Implementation Decisions

### Validation First
- Template fidelity should be enforced through explicit validation reports and tests.
- Export should emit validation artifacts so workbook quality is visible without opening Excel manually.

### Naming Consistency
- Default CLI outputs should resolve under an `output/` directory rather than the process cwd root.
- Output names should keep the existing reference-style `NN.API設計書-機能-操作.xlsx` convention.

### Claude's Discretion
- Exact validation artifact filename.
- Exact threshold for passing workbook validation.

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `web-ui-spec-unpacked-20260327/scripts/generate_api_spec.py` already includes progress-workbook-based naming and detailed workbook generation logic.
- `web-ui-spec-unpacked-20260327/scripts/validate_spec.py` shows the repository pattern for workbook validators, even though it targets UI specs.

### Integration Points
- `scripts/docapi_cli.py` should expose workbook validation artifacts in the generate/repair flow.
- `scripts/generate_api_spec.py` and `scripts/batch_api_spec.py` should align on naming helpers.

</code_context>

<specifics>
## Specific Ideas

- Add an API-specific workbook validator rather than reusing the UI validator unchanged.
- Fix the current mismatch between naming tests and default output path behavior.

</specifics>

<deferred>
## Deferred Ideas

- Pixel-level workbook snapshot diffing

</deferred>
