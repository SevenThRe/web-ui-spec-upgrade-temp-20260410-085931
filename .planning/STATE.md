# State

## Project Reference

See: `.planning/PROJECT.md` (updated 2026-04-07)

**Core value:** Generate trustworthy, reviewable API and UI design documents from real code and real templates without leaking sensitive source data to the cloud.
**Current focus:** Milestone v0.1 definition and roadmap initialization

## Current Position

Phase: 1 - API Scan Entry
Plan: 01 complete
Status: Ready for 01-02 planning/execution
Last activity: 2026-04-07 — Completed 01-01 packaged scan CLI and deterministic `scan.json`

## Session State

Stopped at: Completed 01-01-PLAN.md
Resume file: `.planning/phases/01-api-scan-entry/01-02-PLAN.md`

## Accumulated Context

- Existing generator scripts already cover deterministic Excel export, reference-style sheet cloning, SQL-to-Japanese processing detail rendering, and progress workbook naming.
- Current pain point is not raw generation anymore; it is pipeline completeness, repeatability, and review quality across many APIs.
- The intended architecture is local-first and enterprise-oriented, with Ollama compatibility and AI agents focused on review and repair.
- Phase 1 decisions are now captured in `.planning/phases/01-api-scan-entry/01-CONTEXT.md`, including CLI direction, scan result presentation, artifact contracts, and baseline config fidelity rules.
- `docapi scan` now accepts explicit `--api`, `--package`, and `--path` targets plus root and output flags through an editable-install console entrypoint.
- The scan stage now emits deterministic candidate records and `scan.json` with stable `HTTP method + API path` dedupe behavior, confidence labels, controller evidence, and warning capture.
- Phase 1 fixture coverage now locks package normalization, back-root inference from `--path`, duplicate endpoint warnings, and non-literal mapping confidence downgrade behavior.
