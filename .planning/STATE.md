---
gsd_state_version: 1.0
milestone: v0.4
milestone_name: Promotion & Historical Quality Intelligence
status: ready
stopped_at: Phase 31 planning is complete; next action is `$gsd-execute-phase 31`
last_updated: "2026-04-09T10:27:58.4863212+09:00"
last_activity: 2026-04-09 -- Phase 31 planned with shared-component contract, generator, and validator waves
progress:
  total_phases: 16
  completed_phases: 15
  total_plans: 19
  completed_plans: 16
  percent: 84
---

# State

## Project Reference

See: `.planning/PROJECT.md` (updated 2026-04-08)

**Core value:** Generate trustworthy, reviewable API and UI design documents from real code and real templates without leaking sensitive source data to the cloud.
**Current focus:** Phase 31 — reference-workbook-ui-spec-standardization-for-shared-vue-co

## Current Position

Phase: 31
Plan: 0 of 3 planned
Status: Ready to execute Phase 31
Last activity: 2026-04-09 -- Phase 31 planned with 31-01/31-02/31-03 and QUAL-07/QUAL-08 mapping

## Session State

Stopped at: Phase 31 planning is complete; next action is `$gsd-execute-phase 31`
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
- Phase 31 now targets shared-component UI-spec standardization using `reference/21.UI設計書-共通部品(項目表示ボックス).xlsx` and `E:\WorkSpace\socia2026\front\front\src\view\components\itembox.vue` as the first canonical pair.
- That reference pair shows a component-spec pattern distinct from API sheets: cover/header linkage, external overview, object-level layout contract, prop/event contract, usage snippet, visual-rule prose, and embedded example images.
- The first explicit extraction hazard is source drift between workbook parameter `repeatDrag` and the live Vue prop `repeatDragFlag`; the future generator/gate should report this instead of silently aliasing it.
- Phase 31 is now planned as three waves:
  - `31-01` adds `component_contract` extraction, canonical sample/config, and analyzer support via `--component-file`
  - `31-02` renders shared-component workbooks from that contract and makes example blocks deterministic with donor-image preservation or `[ILLUSTRATION PLACEHOLDER]` text
  - `31-03` adds component-mode validation plus workbook-to-code drift reporting through optional `--analysis-json`

### Roadmap Evolution

- Phase 9 added: Wave batch executor and run-state persistence
- Phase 10 added: AI team workflow and role contracts
- Phase 11 added: Feedback learning loop for writer and gate hardening
- Phase 9 completed with deterministic batch execution and persisted run-state evidence
- Phase 10 completed with canonical AI workflow and role-contract documentation
- Phase 11 completed with verified feedback ingestion/classification and canonical feedback-loop documentation
- Phase 12 completed with a durable batch control-plane view derived from planner, executor, and run-local artifacts
- Phase 13 completed with durable owner routing and handoff artifacts for reviewer/repairer and other stage owners
- Phase 14 completed with a multi-pattern workbook validation layer that keeps gate-compatible `status/issues` output
- Phase 15 completed with glossary enrichment that merges base glossary JSON, docs, and workbook terminology into one lookup contract
- Phase 16 completed: the API-spec runtime spine, assets/config, and core regression coverage were promoted into the repo root, and `scripts/docapi.py` now prefers the promoted `scripts/docapi_cli.py`
- Phase 17 completed: the main `docapi` CLI now exposes batch planning, execution, control-plane refresh, owner routing, and batch summary over the promoted repo-root execution surface
- Phase 18 completed: classified feedback now opens durable writer/gate/regression work items and operators can track them through `docapi feedback-work` and `docapi work-items`
- Phase 19 completed: accepted baseline comparison now emits `accepted_comparison.json` and can run directly or as part of `docapi gate --accepted-baseline ...`
- Phase 20 added: Product-grade AI agent team and workflow specification
- Phase 20 planned: canonical product-spec doc under `docs/ai-team-product-spec.md`, aligned supporting workflow docs, and a validation contract that checks roles, states, operator surface, feedback schema, portal-gap wording, and downstream hooks
- Phase 20 executed: `docs/ai-team-product-spec.md` is now the canonical product contract, `docs/ai-team-workflow.md` and `docs/feedback-learning-loop.md` now defer to it, and later implementation synced the operator surface, work-item loop, and accepted-baseline evidence back into those canonical docs
- Phase 21 added: Product homepage information architecture and positioning
- Phase 22 added: Flow-centric landing hero and visual narrative system
- Phase 23 added: Operator app information architecture and workflow refactor
- Phase 24 added: Shared terminology, bilingual content, and design-system hardening
- Phase 25 added: End-to-end product polish, acceptance, and operator rollout
- Corrected a phase-number race after parallel phase-add attempts so appended product phases now occupy 21-25 deterministically
- Phase 21 executed: `docs/product-surface-ia.md` now defines the homepage/app route split, audience model, and shared content structure for the product surface
- Phase 22 executed: `product-surface/index.html` plus shared CSS/JS now provide a flow-centric homepage prototype under `/`
- Phase 23 executed: `product-surface/app/index.html` now provides an operator workspace organized around workflow rail, queue, evidence, routing, and a lower-priority admin shelf
- Phase 24 executed: `docs/product-language-system.md` plus shared UI updates now normalize English/Japanese paired terminology and reusable component patterns across `/` and `/app`
- Phase 25 executed: `README.md` and `docs/product-surface-acceptance.md` now document launch, acceptance, and prototype limits, and render verification was captured with Playwright screenshots
- Phase 26 added: Live product homepage implementation in the real frontend
- Phase 27 added: Live operator app refactor in the production routes
- Phase 28 added: Production design system and bilingual content integration
- Phase 29 added: Production acceptance, cutover, and removal of prototype drift
- Phase 30 added: Controlled self-learning upgrade surface for docapi
- Phase 30 planned: `30-01` governs writer/gate learning proposal lifecycle and immutable rule-pack activation boundaries, and `30-02` adds curated accepted-baseline family adoption plus automatic family resolution for compare/gate flows
- Phase 30 executed: both learning-governance waves now ship in the promoted repo-root runtime, and verification passed for `QUAL-05` and `QUAL-06`
- Phase 26 executed: the real homepage in `docapi-tools/portal-web/src/pages/LandingPage.tsx` now serves as the product portal with live summary data, interactive hero flow, bilingual copy, and a useful launch strip
- Phase 27 executed: `docapi-tools/portal-web/src/pages/AppPage.tsx` now presents task creation, queue/history, task inspection, retry, and artifact delivery in a clearer operator layout
- Phase 28 executed: `docapi-tools/portal-web/src/lib/i18n.ts` and shared route components now align homepage and operator app around one bilingual product language and visual system
- Phase 29 executed: the real SPA was built, tested, browser-validated through `docapi server`, documented as the frontend source of truth, and recorded as the authoritative surface instead of the prototype thread
- Phase 31 added: Reference-workbook UI-spec standardization for shared Vue components
- Phase 31 planned: `31-01` defines the shared-component contract/analyzer/sample surface, `31-02` renders the workbook, and `31-03` validates workbook-to-code drift and example placeholders
