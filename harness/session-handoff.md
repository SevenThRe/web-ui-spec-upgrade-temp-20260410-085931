# Session Handoff

## Current State

- Milestone `v0.4 Promotion & Historical Quality Intelligence` is now active.
- The current execution entrypoint is Phase 16: `Promote API-spec tooling into the primary package`.
- `REQUIREMENTS.md`, `ROADMAP.md`, `PROJECT.md`, `MILESTONES.md`, and `STATE.md` now reflect the v0.4 planning scope.
- Phase 16 already has context and a first executable plan:
  - `.planning/phases/16-promote-api-spec-tooling-into-the-primary-package/16-CONTEXT.md`
  - `.planning/phases/16-promote-api-spec-tooling-into-the-primary-package/16-01-PLAN.md`
- GSD phases 10 and 11 are complete, and phases 12-15 are now also complete on disk.
- `docs/ai-team-workflow.md` is the repository-level canonical AI team flow.
- `docs/feedback-learning-loop.md` is the repository-level canonical feedback-hardening flow.
- `.planning/milestones/v0.3-MILESTONE-AUDIT.md` records a passed milestone audit for v0.3.
- v0.3 archive files and local git tag/commit now exist.
- v0.4 was initialized directly from the current active scope in `PROJECT.md` without a separate research pass.

- v0.3 delivered four new repo-local team-ops and quality-hardening capabilities:
  - `batch_control_plane.py`
  - `batch_stage_workflow.py`
  - `validate_workbook_patterns.py`
  - `enrich_project_glossary.py`
- The batch skill now documents these new operating surfaces in `skills/docapi-batch-runner/SKILL.md`.
- Repo-local tests now cover both new v0.3 additions:
  - `skills/docapi-batch-runner/tests/test_validate_workbook_patterns.py`
  - `skills/docapi-batch-runner/tests/test_enrich_project_glossary.py`

- Repo startup is now governed by `AGENTS.md` and `scripts/init-harness.ps1`.
- `skills/web-ui-spec-harness/` is the operating skill for repo workflow and state tracking.
- `web-ui-spec/` remains the primary domain package for UI-spec generation.
- `docapi` now has two layers:
  - engineering-stage commands such as `scan`, `analyze`, `draft`, `generate`, `review`, `repair`
  - user-facing commands `init`, `config`, `run`, `runs`, and `gate`
- Top-level `docapi --help` now presents a product-style entrypoint:
  - recommended user flow is shown first
  - command groups are separated into user-facing, advanced, and maintenance sections
  - `doctor` is available as a friendlier alias for `health`
- Product-layer commands now have friendlier error messages for common mistakes:
  - `run` explains missing target selection and multi-candidate selection failures with next-step guidance
  - `gate --latest` explains missing run history and points users toward `run` or explicit `--run-dir`
- `runs` now acts more like a lightweight run browser:
  - each run summary includes `overall_status`
  - filters now include `--latest`, `--status`, `--api-contains`, and `--provider`
- `run` now ends with a concise product-style completion summary:
  - API
  - overall run status
  - run directory
  - published workbook name
  - next recommended commands
  Internal analysis/export noise is suppressed for normal `run` usage unless `--verbose` is used.
- `gate` non-JSON output now matches that product style:
  - run directory
  - overall gate status
  - approval gate status with findings count
  - postcheck gate status with findings count
  - next recommended commands
- `docapi init` now writes reusable defaults into `DOCAPI_HOME/cli_config.json`, and `run`/`generate`/`scan` consume those defaults automatically.
- In a real terminal, `docapi init` now behaves like a lightweight setup wizard:
  - detects a recommended provider from current machine config when possible
  - proposes that provider as the default
  - prints a summary plus next commands after saving
- `docapi config` can now inspect and update `cli_config.json` directly, including `--unset`, `--reset`, and `--wizard`, so users do not need to rerun `init` just to change one default.
- `docapi run` is the user-facing alias for the full end-to-end `generate` flow.
- `docapi runs` lists recent run directories, and `docapi gate` can target either `--run-dir` or the latest run automatically.
- Generate and repair runs now emit `workbook_validation.json`, and repair runs preserve `api_config.before_repair.json`, `repair_report.json`, and `api_spec.repaired.xlsx`.
- `docapi-tools` public release version is now `0.1.1` and supports `health`, `self-update`, and `release`.
- Windows users can now install without a preinstalled Python runtime via the managed-runtime GitHub release installer.
- User-local config can live under `DOCAPI_HOME` / `~/.docapi` and survives package updates.
- The current full API-spec suite passes, and isolated venv install plus maintainer release generation were both verified.
- A newer regression-fix artifact now exists at `output/API設計書-外部データ取込-表示_レスポンス修正版.xlsx`.
- The latest specialized config for that workbook is `output/gaibudatatorikomi_show_api_config_v2.json`.
- `gaiBuDataTorikomi/show` now uses a dedicated response-contract model that separates raw parameter hierarchy (`param_name`) from Japanese item labels (`item_name`) and item descriptions.
- The latest `show` workbook restores the older formal structure for `APIシーケンス&DFD`, `レスポンスAPIパラメーター`, and `処理詳細`.
- A newer workbook `output/API設計書-外部データ取込-表示_処理詳細SQL版.xlsx` now restores XML/MyBatis-derived SQL blocks in `処理詳細`.
- The latest config for that SQL-rich workbook is `output/gaibudatatorikomi_show_api_config_v3.json`.
- A newer corrected workbook now exists at `output/API設計書-外部データ取込-表示_修正版v4.xlsx`.
- The latest specialized config is `output/gaibudatatorikomi_show_api_config_v4.json`.
- `APIシーケンス&DFD` now expands database accesses one table per row instead of packing `A / B / C` into one `H` cell.
- `レスポンスAPIパラメーター` now normalizes generated data rows against stable templates so row 33 no longer inherits a tall donor height and rows 77/78 no longer inherit borderless donor styles.
- The current best workbook baseline is `output/API設計書-外部データ取込-表示_修正版v5.xlsx`.
- `APIシーケンス&DFD` `H` cells now resolve logical table labels from DDL comments and render `論理名(物理名)` such as `権限グループ(role_groups)`.
- `処理詳細` text writers now force non-shrinking alignment, preventing long prose cells from silently shrinking below the `C9` visual standard.
- The latest baseline is `output/API設計書-外部データ取込-表示_修正版v8.xlsx`, generated from `output/gaibudatatorikomi_show_api_config_v5.json`.
- `processing_detail` prose now derives Japanese labels from the response contract tree instead of hardcoding field-name wordlists; examples include `体系項目一覧を取得する。` and `就業体系列表を取得する。`.
- Regression coverage now exists in `web-ui-spec-unpacked-20260327/tests/test_api_workbook_validation.py` for the `show` workbook's critical sequence/style cells.
- A reusable glossary-extraction pipeline now exists:
  - `scripts/extract_project_glossary.py` produces external JSON from DDL + Java + frontend comments
  - `scripts/project_glossary.py` provides normalized lookup helpers
  - `build_api_config_from_analysis.py` and `docapi_cli.py` accept `--project-glossary`
- `docapi glossary` is now the preferred entrypoint for glossary extraction; the standalone extractor script remains the underlying implementation.
- The current extracted glossary artifact is `output/project_glossary_socia2026_v1.json`.
- A CLI-produced glossary artifact also exists at `web-ui-spec-unpacked-20260327/output/project_glossary_socia2026_v2.json`.
- `docapi draft` / `docapi generate` now auto-create a run-local `project_glossary.json` when `--project-glossary` is omitted, and `manifest.json` records that artifact plus a `project_glossary` pipeline step.
- `extract_api_inventory.py` now expands finite dynamic path variables from controller code, so `/api/{functionId}/show`-style endpoints can surface as concrete scan candidates such as `/api/gaibuDataTorikomiSyainKoumoku/show`.
- `analyze_code.py` now uses the same expansion behavior inside `extract_controller_endpoints`, so concrete expanded URLs map back to the underlying dynamic-route controller during analysis.
- A heuristic root-scope bug is now fixed: when both `--back-root` and `--front-root` are present, analysis/project-root resolution now prefers the inferred backend project root instead of widening to the front/back common ancestor. This avoids full-monorepo recursive backend globbing.
- The current end-to-end glossary-backed workbook baseline is `output/API設計書-外部データ取込-表示_修正版v9.xlsx`, generated from `output/gaibudatatorikomi_show_api_config_v6.json`.
- Request-sheet `L8/M8` intentionally remain `Kosugi 11pt` because the donor template uses that metadata style there; response-sheet `L8/M8` remain `Kosugi 9pt`.
- `gaibuDataTorikomi*/show` no longer silently drops to the generic fallback path when a concrete dynamic URL is targeted.
- Concrete `gaibuDataTorikomiSyainKoumoku/show` now reuses the specialized gaibudata-show builder, narrows the response contract to the 社員項目 variant, writes sequence request communication as `show`, and publishes `output/API設計書-外部データ取込(社員項目)-表示.xlsx`.
- Unsupported concrete `gaibuDataTorikomi*/show` function IDs now fail fast in `build_api_config_from_analysis.py` instead of generating low-quality generic workbooks.
- API-spec `cover.api_id` now keeps the `/api/` prefix, so generated workbooks render `表紙!C8` as `api/...` rather than the older stripped form.
- `APIシーケンス&DFD` now uses a split header layout for API workbooks:
  `C9` = physical API path without `api/`,
  `A10` = client component,
  `C10` = API title,
  and step rows begin at 11.
- The latest verified 社員項目 workbook is `output/API設計書-外部データ取込(社員項目)-表示.xlsx`, published from run dir `output/20260408-051305_post_api_gaibudatatorikomisyainkoumoku_show`.
- That latest run remains fully script-driven. Evidence: `manifest.json` records `engine: heuristic` and `provider.name: none`, so the produced XLSX quality is currently coming from code/heuristics, not an active LLM provider.
- A phase-1 dual-judge gate architecture now exists:
  - `docapi approve` writes `approval_trust.json`, `approval_quality.json`, `approval_gate.json`
  - `docapi postcheck` writes `postcheck_snapshot.json`, `postcheck_trust.json`, `postcheck_quality.json`, `postcheck_gate.json`
  - trust and quality are intentionally separated, and approval vs postcheck are separate stages
  - provider-backed judge calls are advisory only; AI does not directly rewrite workbooks.
- Repo-local gate skills now exist under `web-ui-spec-unpacked-20260327/skills/`:
  - `api-spec-gate-trust`
  - `api-spec-gate-quality`
  These are the single-source prompt/rubric bundles for future AI judges.
- `scripts/api_gate.py` is now the main orchestration module for deterministic trust/quality gate reports plus optional per-judge provider prompts.
- `api_quality_gate.py` now narrows concrete `gaibuDataTorikomi*/show` routes as well as the generic `/api/gaiBuDataTorikomi/show`, preventing false approval failures on specialized dynamic-route variants like 社員項目.
- The latest real gate verification used run dir `output/20260408-054624_post_api_gaibudatatorikomisyainkoumoku_show`:
  - `approve` => `review`
  - `postcheck` => `pass`
- OpenAI-hosted judge support now exists:
  - provider name: `openai`
  - config path fields live in `configs/provider_config.json`
  - default model: `gpt-5-codex`
  - runtime can derive endpoint/model from `~/.codex/config.toml`
  - runtime can derive API key from `~/.codex/auth.json`
  - env vars `OPENAI_API_KEY`, `OPENAI_PROJECT`, `OPENAI_ORG_ID` remain optional overrides
- Shared provider instantiation now lives in `scripts/provider_runtime.py`; both draft/provider advisory and gate/provider judge calls use the same runtime path instead of duplicating Ollama-only logic.
- `generate` can now auto-run the gate chain when invoked with `--ai-gate report|strict`.
  In that mode the run directory will already contain both approval and postcheck artifacts without requiring separate CLI invocations.
- A repo-local batch skill now exists at `skills/docapi-batch-runner/`.
  It does not promote the snapshot package; instead it standardizes batch planning around the current snapshot execution root and adds `scripts/summarize_docapi_batch.py` for run-root aggregation.
- The new batch summary helper has been verified against the current `output/` directory and writes `output/batch-summary.json`.
- The batch skill now also includes `scripts/plan_docapi_batch.py`, which converts target lists into wave-based `docapi generate` plans and can emit both JSON and a wave-ordered `.ps1` script.
- Verified planner outputs currently exist at:
  - `output/batch-plan-inline.json`
  - `output/batch-plan-inline.ps1`
  - `output/batch-plan-file.json`
- Latest auto-gated real run:
  `output/20260408-060205_post_api_gaibudatatorikomisyainkoumoku_show`
  pipeline summary:
  - `approval_gate` => `review`
  - `postcheck_gate` => `pass`
  - provider => `skipped (provider=none)`
- Current local provider resolution on this machine is now Codex-native and auditable:
  - `load_provider_config(None)` resolves `config_path = C:\Users\ISI202502\.codex\config.toml`
  - manifest/runtime metadata now records `provider.config_source = codex_config`
  - OpenAI auth metadata now records `provider.openai.auth_source = codex_auth`
  - the extra user override file `~/.docapi/provider_config.json` was removed to avoid shadowing Codex settings
- The OpenAI-compatible provider is now adapted to the user's `sub2api` backend:
  - requests include `instructions`
  - `input` uses Responses API message-list format
  - SSE (`text/event-stream`) responses are parsed into normal provider output
- A real OpenAI-backed approval gate has now been verified on this machine without exporting `OPENAI_API_KEY`:
  - command: `python -m scripts.docapi_cli approve --run-dir C:\Users\ISI202502\Desktop\web-ui-spec-upgrade\output\20260408-054624_post_api_gaibudatatorikomisyainkoumoku_show --provider openai`
  - result: `status=review findings=1`

## Open Decisions

- Whether Phase 16 should promote only the stable API-spec core, or also fold in some v0.3 repo-local orchestration helpers immediately.
- Whether Phase 17 should present the operator-facing surface as a promoted CLI command family, a wrapper command, or a thin workflow shell over existing artifacts.
- Whether Phase 18 should emit work items as JSON queue files, markdown todo artifacts, or both.
- Whether Phase 19 should use a curated accepted-output registry first, or infer family baselines from directory conventions.

- Whether to promote API-spec tooling from `web-ui-spec-unpacked-20260327/` into the primary package.
- Whether to install repo skills globally into `C:\Users\ISI202502\.codex\skills\`.
- Whether to treat `openpyxl` print-area warnings as acceptable noise or normalize the template/workbook metadata to suppress them.
- Whether GitHub Releases should remain the primary remote install/update channel or later be replaced by PyPI / another artifact host.
- Whether to pin the `uv` bootstrap URL to a fixed release instead of `releases/latest`.
- Whether `generate` should later invoke `approve` and `postcheck` automatically in strict mode instead of requiring explicit operator commands.
- Whether provider-backed judge outputs should later affect exit codes or remain advisory-only until enough human-labeled gate data exists.
- Whether the default OpenAI judge model should remain `gpt-5-codex` or later move to a newer Codex/OpenAI model after production validation.
- Whether `generate --ai-gate strict --provider openai` should become the default release path once a real OpenAI-backed live validation run is completed and judged stable.
- Whether `docapi-batch-runner` should remain repo-local only or later be installed globally into `C:\Users\ISI202502\.codex\skills\`.
- Whether the next batch capability step should be a planner for API target lists, or direct promotion of a deterministic batch executor into the primary CLI.
- Whether the next enhancement after planning should be a true batch executor that runs one planned wave at a time and persists per-wave status, instead of only emitting commands.
- Whether approval `review` should already block export in strict mode for production use, or whether only `fail` should block until the review-rate is better calibrated.
- Whether a second provider/backend should be added for judge diversity beyond local Ollama.
- Whether `review` should remain as a legacy aggregate command or later be redefined as a thin alias over `postcheck`.
- Whether `dataRowEndNumber` should remain documented for `show`: it exists in the older formal workbook, but current front/back runtime evidence is weaker than for the other restored fields.
- Whether the SQL-rich `処理詳細` should stay fully expanded or be condensed: the current workbook now includes actual `[取得SQL]` blocks, which improves fidelity but substantially increases row count.
- Whether sequence `H` should prefer DDL `TableName:` labels or SQL `COMMENT='...'` labels when both exist; current implementation prefers `TableName:` first and then falls back to DDL `COMMENT`.
- Whether to externalize processing-detail narrative normalization into a project glossary/config file; current implementation derives from `item_name` first and only uses generic prefix-stripping rules in code.
- Whether explicit `--project-glossary` runs should also snapshot a copy into the run directory for stronger reproducibility; current implementation only auto-materializes a local glossary when the flag is omitted.
- Whether dynamic path-variable expansion should later support additional finite-value sources beyond string `switch` / direct equality checks, such as enum constants, map registries, or external resolver classes.
- Whether heuristic analysis should later distinguish “backend project root” and “frontend discovery root” explicitly in function signatures instead of inferring a single `project` root.
- Whether the same fail-fast policy should be extended beyond `gaibuDataTorikomi*/show` to other high-risk API families where a generic fallback workbook is worse than a hard error.
- Whether additional concrete gaibudata variants (`gaibuDataTorikomiPayment`, `gaibuDataTorikomiSyugyoKinmu`, and future function IDs) should get further branch-specific narrowing instead of the current “shared specialized builder + per-branch pruning” level.

## Resume Checklist

1. Run `powershell -File scripts/init-harness.ps1`
2. Read `harness/progress.md`
3. Read `.planning/PROJECT.md`, `.planning/REQUIREMENTS.md`, and `.planning/ROADMAP.md`
4. Start with `Phase 16: Promote API-spec tooling into the primary package`
5. Read `.planning/phases/16-promote-api-spec-tooling-into-the-primary-package/16-CONTEXT.md`
6. Read `.planning/phases/16-promote-api-spec-tooling-into-the-primary-package/16-01-PLAN.md`
7. Pick one track from `harness/feature-list.json`
8. Verify whether the next task should stay in repo-local `skills/docapi-batch-runner/` or promote selected snapshot files into the primary package
9. If continuing CLI productization, build on the published public repo `https://github.com/SevenThRe/docapi-tools`; the current public baseline is release `v0.1.1`
10. If continuing multi-API throughput or quality hardening, start from `skills/docapi-batch-runner/SKILL.md`, then use:
   - `skills/docapi-batch-runner/references/ai-team-role-contracts.md`
   - `skills/docapi-batch-runner/references/batch-control-plane.md`
   - `skills/docapi-batch-runner/references/stage-owned-workflow.md`
   - `skills/docapi-batch-runner/references/multi-pattern-validation.md`
   - `skills/docapi-batch-runner/references/glossary-enrichment.md`
   - `docs/ai-team-workflow.md`
   - `docs/feedback-learning-loop.md`
11. If the next step is feedback-driven hardening, inspect the verified example artifacts:
   - `tmp_cli_runs/phase11-feedback-record.json`
   - `tmp_cli_runs/phase11-feedback-classification.json`
12. If the next step is v0.3 follow-up validation, inspect:
   - `tmp_cli_runs/phase9/batch-control-plane.json`
   - `tmp_cli_runs/phase9/batch-stage-workflow.json`
   - `tmp_cli_runs/phase14/multi-pattern-validation.json`
   - `tmp_cli_runs/phase15/project_glossary.enriched.json`
