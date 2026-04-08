---
gsd_state_version: 1.0
milestone: v0.2
milestone_name: CLI Distribution & Hot Update
status: ready_for_archive
stopped_at: Review audit and archive milestone when git worktree is safe
last_updated: "2026-04-08T16:43:53+09:00"
last_activity: 2026-04-08 — Completed phases 9-11, normalized roadmap/state, and wrote the v0.2 milestone audit
progress:
  total_phases: 7
  completed_phases: 7
  total_plans: 7
  completed_plans: 7
---

# State

## Project Reference

See: `.planning/PROJECT.md` (updated 2026-04-08)

**Core value:** Generate trustworthy, reviewable API and UI design documents from real code and real templates without leaking sensitive source data to the cloud.
**Current focus:** v0.2 work is complete on disk; next safe step is milestone archive or next-milestone setup after isolating unrelated git changes

## Current Position

Phase: None - all v0.2 phases complete
Plan: n/a
Status: Audit written; milestone archive pending because the current worktree contains broad unrelated changes
Last activity: 2026-04-08 — Completed phases 9-11 and prepared `.planning/v0.2-MILESTONE-AUDIT.md`

## Session State

Stopped at: Review audit and decide when to archive/tag v0.2
Resume file: `None`

## Accumulated Context

- Existing generator scripts already cover deterministic Excel export, reference-style sheet cloning, SQL-to-Japanese processing detail rendering, and progress workbook naming.
- Current pain point is not raw generation anymore; it is pipeline completeness, repeatability, and review quality across many APIs.
- The intended architecture is local-first and enterprise-oriented, with Ollama compatibility and AI agents focused on review and repair.
- Phase 1 decisions are now captured in `.planning/phases/01-api-scan-entry/01-CONTEXT.md`, including CLI direction, scan result presentation, artifact contracts, and baseline config fidelity rules.
- `docapi scan` now accepts explicit `--api`, `--package`, and `--path` targets plus root and output flags through an editable-install console entrypoint.
- The scan stage now emits deterministic candidate records and `scan.json` with stable `HTTP method + API path` dedupe behavior, confidence labels, controller evidence, and warning capture.
- Phase 1 fixture coverage now locks package normalization, back-root inference from `--path`, duplicate endpoint warnings, and non-literal mapping confidence downgrade behavior.
- `docapi generate` and `docapi analyze` now reuse the scan stage, accept `--pick`, `--yes`, and `--non-interactive`, and create isolated run directories per selected API.
- Each selected run now persists `scan.json`, `analysis.json`, and `manifest.json`, with manifest metadata recording `selected_api`, `selected_index`, timestamps, warnings, and artifact paths.
- `analyze_code.py` now exposes a callable `run_analysis(...)` helper and resolves URL-driven controllers for shortcut Spring annotations like `@PostMapping` and `@GetMapping`.
- The Phase 1 fixture now includes service, mapper, and MyBatis XML evidence so integration tests can assert controller-to-XML analysis without manual file hunting.
- `build_api_config_from_analysis.py` now converts wrapped `analysis.json` artifacts into deterministic baseline `api_config.json` with clean `cover`, `api_info`, `request_params`, and `response_params` sections plus baseline skeleton content.
- `api_config_schema.py` now validates baseline API config structure before `docapi draft` or `docapi generate` declares a run complete.
- `docapi draft` and `docapi generate` now end Phase 1 with four run artifacts: `scan.json`, `analysis.json`, `api_config.json`, and `manifest.json`.
- `docapi generate` now extends to workbook export with `api_spec.xlsx` and `export.json` while preserving deterministic run artifacts.
- Provider settings are now explicit via `configs/provider_config.json` and `scripts/provider_config.py`, with default `provider=none` deterministic behavior.
- Ollama provider integration and audit artifacts are now available through `scripts/providers/ollama_provider.py` and `scripts/provider_audit.py`.
- Provider-enabled runs persist `audit.jsonl` plus `llm/prompts`, `llm/responses`, and `llm/decisions` artifacts in each run directory.
- `docapi review --run-dir <dir>` now produces `review_findings.json` that combines config quality findings and workbook validation evidence.
- `docapi repair --run-dir <dir>` now applies allowlisted `api_config.json` repairs, writes `api_config.before_repair.json` plus `repair_report.json`, and regenerates `api_spec.repaired.xlsx`.
- Generate and repair stages now both persist `workbook_validation.json` so workbook fidelity can be assessed without opening Excel manually.
- Workbook lifecycle handling now closes `openpyxl` objects explicitly, eliminating the Windows/Python 3.13 access violation that previously hit `docapi repair`.
- Full API-spec regression suite is green: `30 passed`.

### Roadmap Evolution

- Phase 9 added: Wave batch executor and run-state persistence
- Phase 10 added: AI team workflow and role contracts
- Phase 11 added: Feedback learning loop for writer and gate hardening
- Phase 9 completed with deterministic batch execution and persisted run-state evidence
- Phase 10 completed with canonical AI workflow and role-contract documentation
- Phase 11 completed with verified feedback ingestion/classification and canonical feedback-loop documentation
