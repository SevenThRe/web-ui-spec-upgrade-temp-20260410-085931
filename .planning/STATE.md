# State

## Project Reference

See: `.planning/PROJECT.md` (updated 2026-04-07)

**Core value:** Generate trustworthy, reviewable API and UI design documents from real code and real templates without leaking sensitive source data to the cloud.
**Current focus:** Milestone v0.1 definition and roadmap initialization

## Current Position

Phase: 1 - API Scan Entry
Plan: 02 complete
Status: Ready for 01-03 planning/execution
Last activity: 2026-04-07 — Completed 01-02 selectable analysis runs with `manifest.json` and `analysis.json`

## Session State

Stopped at: Completed 01-02-PLAN.md
Resume file: `.planning/phases/01-api-scan-entry/01-03-PLAN.md`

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
