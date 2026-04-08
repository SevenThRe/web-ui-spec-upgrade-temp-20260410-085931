# Harness Progress

## 2026-04-08

- Started milestone `v0.3 Team Ops & Quality Hardening` as the next planning cycle after archiving v0.2.
- Rewrote the active planning files for the new milestone:
  - `.planning/PROJECT.md`
  - `.planning/REQUIREMENTS.md`
  - `.planning/ROADMAP.md`
  - `.planning/STATE.md`
  - `.planning/MILESTONES.md`
- Scoped the next roadmap to four phases:
  - Phase 12 `Batch control plane and status tracking`
  - Phase 13 `Stage-owned team workflow execution`
  - Phase 14 `Multi-pattern workbook validation`
  - Phase 15 `Glossary intelligence expansion`
- Mapped current milestone requirements 1:1 to phases using `TEAM-01`, `TEAM-02`, `QUAL-01`, and `QUAL-02`.

- Formalized the follow-up AI orchestration work under GSD phases 10 and 11 instead of jumping straight from executor work into feedback mechanics.
- Added repository-level workflow documentation:
  - `docs/ai-team-workflow.md`
  - `docs/feedback-learning-loop.md`
- Added and verified the missing GSD phase artifacts:
  - `.planning/phases/10-ai-team-workflow-and-role-contracts/10-01-SUMMARY.md`
  - `.planning/phases/10-ai-team-workflow-and-role-contracts/10-VERIFICATION.md`
  - `.planning/phases/11-feedback-learning-loop-for-writer-and-gate-hardening/11-CONTEXT.md`
  - `.planning/phases/11-feedback-learning-loop-for-writer-and-gate-hardening/11-01-PLAN.md`
  - `.planning/phases/11-feedback-learning-loop-for-writer-and-gate-hardening/11-01-SUMMARY.md`
  - `.planning/phases/11-feedback-learning-loop-for-writer-and-gate-hardening/11-VERIFICATION.md`
- Verified the feedback-learning loop against a real Phase 9 run:
  - `ingest_docapi_feedback.py` wrote `tmp_cli_runs/phase11-feedback-record.json`
  - `classify_docapi_feedback.py` wrote `tmp_cli_runs/phase11-feedback-classification.json`
  - the sample issue was classified as a Writer-owned problem with regression follow-up, not a gate miss
- Marked Phases 10 and 11 complete with `gsd-tools`.
- Added `.planning/v0.2-MILESTONE-AUDIT.md` and manually normalized stale top-level GSD state:
  - `.planning/ROADMAP.md`
  - `.planning/STATE.md`
  - `.planning/MILESTONES.md`
- Deliberately stopped before milestone archive/tag creation because the current git worktree contains many unrelated changes; archiving should happen only after isolating the desired file set.

- Added a user-facing CLI layer on top of the stage-oriented `docapi` commands:
  - `docapi init` now writes both `project_config.json` and reusable `cli_config.json` under `DOCAPI_HOME`
  - `docapi run` is now the preferred user-facing alias for the full end-to-end `generate` flow
  - `docapi runs` lists recent run directories under the configured output root
  - `docapi gate` runs `approval|postcheck|both` against either `--run-dir` or the latest run automatically
- Added `docapi config` so saved CLI defaults can now be viewed and changed without re-running `init`:
  - supports showing current `cli_config.json`
  - supports field updates such as `--output-dir`, `--provider`, `--engine`
  - supports `--unset <field>` and `--reset`
  - supports `--wizard` to re-enter the interactive setup flow
- Reworked top-level CLI help toward a more product-style entrypoint:
  - `docapi --help` now highlights the recommended user flow first
  - help text now separates user-facing commands, advanced commands, and maintenance commands
  - added `docapi doctor` as a user-friendly alias of `docapi health`
- Improved user-facing error messages for the product-layer CLI:
  - `docapi run` now explains missing target selection in plain language and gives a concrete example command
  - `docapi run` now explains multi-candidate non-interactive failures by pointing users to `--pick <n>` or `docapi scan`
  - `docapi gate --latest` now explains missing run history by telling users to run `docapi run ...` first or pass `--run-dir`
- `docapi init` now behaves more like a setup wizard in a real terminal:
  - detects a recommended provider from the current machine when available
  - uses that provider as the suggested default during setup
  - prints a saved-defaults summary plus the next recommended commands after setup
- `docapi` scan/generate commands now consume reusable user defaults from `cli_config.json`, so normal runs no longer require long one-shot command lines for roots and gate modes.
- Hardened generate-related subprocess tests to isolate `DOCAPI_HOME`, `HOME`, and `USERPROFILE`, preventing accidental dependence on the real local Codex/OpenAI setup.
- Verified the user-facing CLI layer after `config` addition:
  - targeted regression suites now pass (`17 passed`, `15 passed`, and `31 passed` in broader earlier runs)
  - real command flow verified with `init --json`, `config --json`, `config --output-dir ... --provider openai --json`, and `config --reset --json`
  - verified `docapi --help` now shows the recommended user flow and `docapi doctor --json` works as a health alias
- Verified the new user-facing error layer:
  - targeted regression suite now passes with the new error tests (`20 passed`)
  - confirmed real command output for `docapi run` with no target and `docapi gate --latest` with no runs now shows user guidance instead of raw internal wording
- Extended the repo-local `skills/docapi-batch-runner/` skill with deterministic batch planning:
  - added `scripts/plan_docapi_batch.py`
  - added `references/target-list-format.md`
  - updated `SKILL.md` so API-list batches now prefer a generated plan instead of hand-written command tables
- `plan_docapi_batch.py` accepts repeated `--target` flags or `--targets-file` (text or JSON), normalizes `api|package|path` entries, assigns wave groups, auto-isolates fragile `gaibuDataTorikomi*` targets into serial waves, and can emit both `batch-plan.json` and a wave-ordered `.ps1` script.
- Verified the planner with:
  - inline targets written to `output/batch-plan-inline.json` and `output/batch-plan-inline.ps1`
  - file-based targets written to `output/batch-plan-file.json`
  The current heuristic produced 2 waves for the inline case and correctly isolated `/api/gaibuDataTorikomiSyainKoumoku/show` into a serial wave.
- Added a repo-local batch orchestration skill at `skills/docapi-batch-runner/` for multi-API docapi work.
- The new skill wraps the existing snapshot execution root instead of promoting snapshot files into the primary package:
  - `SKILL.md` now defines API-list batch, config-directory batch, and run-summary triage flows
  - `references/batch-summary.md` documents summary fields and follow-up actions
  - `scripts/summarize_docapi_batch.py` scans an `output/` root, reads run-local `manifest.json` / `export.json` / `review_findings.json` / `repair_report.json`, and emits an aggregate batch summary
- Fixed the generated `agents/openai.yaml` prompt so the repo-local skill explicitly references `$docapi-batch-runner`.
- Verified the new skill with the skill validator and a real summary run against the current repo `output/` directory; the current summary classifies the five existing run directories as `review`, which matches the present mix of missing gates and approval-review statuses.
- Switched the active local OpenAI/Codex provider source back to Codex-native config:
  - removed the extra user override file `~/.docapi/provider_config.json`
  - `load_provider_config(None)` now resolves this machine from `C:\Users\ISI202502\.codex\config.toml`
  - OpenAI credentials resolve from `C:\Users\ISI202502\.codex\auth.json` when `OPENAI_API_KEY` is not exported
- Hardened the OpenAI-compatible provider for the user's Codex backend:
  - `/responses` requests now include `instructions`
  - `input` is now emitted in message-list format instead of a bare string
  - SSE (`text/event-stream`) responses are now parsed correctly instead of being treated as invalid JSON
- Added explicit provider audit metadata to runtime settings and manifests:
  - `provider.config_source` now records whether settings came from a file, defaults, or derived Codex config
  - `provider.openai.auth_source` now records whether credentials came from env or Codex auth
  - `provider.openai.auth_path` records the resolved auth.json path for auditability
- Updated `docs/docapi-cli-quickstart.md` and `docs/api-gate-architecture.md` so OpenAI/Codex judge setup documents the `~/.codex/config.toml + ~/.codex/auth.json` path instead of only env vars.
- Verified the provider chain on this machine now resolves as:
  - `config_path = C:\Users\ISI202502\.codex\config.toml`
  - `config_source = codex_config`
  - `openai.auth_source = codex_auth`
  - `openai.auth_path = C:\Users\ISI202502\.codex\auth.json`
- Verified targeted provider/gate tests still pass after the Codex-auth + SSE changes: `16 passed`.
- Verified a live OpenAI-backed gate call now succeeds on this machine without exporting `OPENAI_API_KEY`:
  - `python -m scripts.docapi_cli approve --run-dir C:\Users\ISI202502\Desktop\web-ui-spec-upgrade\output\20260408-054624_post_api_gaibudatatorikomisyainkoumoku_show --provider openai`
  - result: `status=review findings=1`
- Added an `openai` provider so AI judge stages no longer require local Ollama:
  - new `scripts/providers/openai_provider.py`
  - new shared `scripts/provider_runtime.py`
  - `provider_config.json` / `provider_config.py` now support `provider=openai`
  - default OpenAI judge model is `gpt-5-codex`
  - auth is environment-driven (`OPENAI_API_KEY`, optional `OPENAI_PROJECT`, `OPENAI_ORG_ID`)
- Extended CLI provider choices from `none|ollama` to `none|ollama|openai` for `draft`, `generate`, `approve`, and `postcheck`.
- Added automatic gate chaining during `generate` via `--ai-gate off|report|strict`.
  With `--ai-gate report|strict`, generate now runs:
  `approval gate -> export -> workbook validation -> postcheck gate`
  and persists the gate artifacts in the same run directory and manifest.
- Added OpenAI/Codex usage notes to `docs/docapi-cli-quickstart.md` and documented the provider support in `docs/api-gate-architecture.md`.
- Verified the new automatic gate chain on a real Socia2026 route:
  `python -m scripts.docapi_cli generate --api /api/gaibuDataTorikomiSyainKoumoku/show ... --ai-gate report --output-dir ...`
  now emits `approval_*` and `postcheck_*` artifacts directly in the run dir.
- Verified the latest auto-gated real run:
  `output/20260408-060205_post_api_gaibudatatorikomisyainkoumoku_show`
  contains
  `approval_trust.json`,
  `approval_quality.json`,
  `approval_gate.json`,
  `postcheck_snapshot.json`,
  `postcheck_trust.json`,
  `postcheck_quality.json`,
  `postcheck_gate.json`,
  and the manifest pipeline records `approval_gate=review`, `postcheck_gate=pass`.
- Live OpenAI API execution was not verified from this environment because `OPENAI_API_KEY` was not populated here during this run; provider behavior is covered by mocked tests instead.
- Added phase-1 AI gate architecture for API specs:
  - new dual-judge `docapi approve` stage for draft gating (`approval_trust.json`, `approval_quality.json`, `approval_gate.json`)
  - new dual-judge `docapi postcheck` stage for generated workbook gating (`postcheck_snapshot.json`, `postcheck_trust.json`, `postcheck_quality.json`, `postcheck_gate.json`)
  - provider-backed judge calls remain optional/advisory only in phase 1; deterministic reports remain the source of truth.
- Added `web-ui-spec-unpacked-20260327/scripts/api_gate.py` to separate trust vs quality and approval vs postcheck logic, including workbook snapshot extraction and per-judge provider prompt generation.
- Added repo-local skills `api-spec-gate-trust` and `api-spec-gate-quality` under `web-ui-spec-unpacked-20260327/skills/`, plus rubric references and `docs/api-gate-architecture.md`.
- Updated `docapi-cli-quickstart.md` to document the new gate commands and run artifacts.
- Tightened `api_quality_gate.py` so concrete `gaibuDataTorikomi*/show` routes such as `/api/gaibuDataTorikomiSyainKoumoku/show` use the same narrowed param-coverage rules as the specialized builder instead of being falsely blocked by raw-analysis noise.
- Verified the new gate flow against both fixtures and a real Socia2026 run:
  - real run `output/20260408-054624_post_api_gaibudatatorikomisyainkoumoku_show`
  - `docapi approve` now returns `review` instead of false `fail` for the 社員項目 variant
  - `docapi postcheck` returns `pass` for the same run.
- Updated API-spec generation so `cover.api_id` now preserves the `/api/` prefix instead of stripping it, and verified workbook `表紙!C8` now renders `api/gaibuDataTorikomiSyainKoumoku/show`.
- Reworked `APIシーケンス&DFD` header layout for API workbooks so row 9 `C` renders the physical API path without the `api/` prefix, row 10 renders the client component in `A` and API title in `C`, and the request step still starts at row 11.
- Added regression coverage for the new API-ID and sequence-header layout in `test_build_api_config_from_analysis.py`, `test_api_workbook_validation.py`, `test_api_output_naming.py`, and the phase1 expected fixtures.
- Regenerated `output/API設計書-外部データ取込(社員項目)-表示.xlsx` from CLI and verified both the run-local workbook and the published top-level workbook now match the requested cells:
  `表紙!C8=api/gaibuDataTorikomiSyainKoumoku/show`,
  `APIシーケンス&DFD!C9=gaibuDataTorikomiSyainKoumoku/show`,
  `APIシーケンス&DFD!A10=外部データ取込(社員項目)画面`,
  `APIシーケンス&DFD!C10=外部データ取込(社員項目)初期表示取得API`,
  `APIシーケンス&DFD!C11=show`.
- Reconfirmed the latest generated 社員項目 workbook is script-driven rather than model-driven: run `output/20260408-051305_post_api_gaibudatatorikomisyainkoumoku_show/manifest.json` records `engine=heuristic` and `provider.name=none`.

- Added a repo-level harness layer for `web-ui-spec-upgrade`.
- Installed startup guidance in `AGENTS.md`.
- Added `scripts/init-harness.ps1` to validate core paths and Python syntax.
- Added `skills/web-ui-spec-harness/` as the repo operations skill that coordinates the existing `web-ui-spec` skill.
- Added an API quality gate in `web-ui-spec-unpacked-20260327/` with `quality_report.json` output and `--quality-gate off|report|strict`.
- Verified that current API draft generation is structurally valid but semantically too generic for strict mode.
- Updated `build_api_config_from_analysis.py` so `gaiBuDataTorikomi/show` produces a narrowed, screen-oriented contract instead of dumping internal service variables.
- Updated `docapi_cli.py` so `generate` also publishes a top-level workbook into the chosen `output/` directory using the reference-style filename.
- Regenerated `output/API設計書-外部データ取込-表示.xlsx` and confirmed the file exists under the repo-root `output/` directory.
- Calibrated `api_quality_gate.py` so `gaiBuDataTorikomi/show` compares against the API surface contract, not internal service-local map keys.
- Verified the current `gaibudatatorikomi show` draft reaches `quality_report.status=pass` and `score=100`.
- Confirmed that `SociaX_ドキュメント進捗.xlsx` does not currently expose a reliable sequence number row for the generic `外部データ取込-表示` API name, so numbering remains evidence-blocked for this artifact.
- Added `docapi review --run-dir <dir>` with machine-readable `review_findings.json` output.
- Added `docapi repair --run-dir <dir>` with safe config-only fixes, `api_config.before_repair.json`, `repair_report.json`, and `api_spec.repaired.xlsx`.
- Added API workbook validation via `workbook_validation.json` and wired it into both generate and repair flows.
- Fixed a Windows/Python 3.13 crash path by explicitly closing `openpyxl` workbooks after generation and validation.
- Verified the full API-spec regression suite passes: `30 passed`.
- Verified a practical `generate -> review -> repair` flow against the fixture-backed `aplAprList/show` API.
- Upgraded `docapi-tools` package version to `0.2.0`.
- Added runtime/package health support via `scripts/runtime_support.py` and `docapi health`.
- Added release/update support via `scripts/release_tools.py`, `docapi self-update`, and `docapi release`.
- Added `DOCAPI_HOME` / `~/.docapi` config override support so user-local config survives package updates.
- Verified wheel install in an isolated venv, including `docapi --version`, `docapi health --json`, and `docapi self-update --check --json`.
- Verified maintainer release generation via `python -m web-ui-spec-unpacked-20260327.scripts.docapi_cli release --output-dir tmp_docapi_release --base-url https://example.com/docapi/v0.2.0 --json`.
- Reworked the `gaiBuDataTorikomi/show` specialized response contract so `パラメータ名/階層`, `項目名`, and `項目説明` are modeled separately instead of collapsing into one field.
- Restored the `show` response workbook structure to old-form quality by adding the `data` envelope, nested response expansion, `○/△` conditionality, and function-scoped notes for payment/syugyo-only fields.
- Restored `APIシーケンス&DFD` for `show` to a 5-step business flow with DB read markers, based on the older formal workbook.
- Simplified `処理詳細` for `show` back toward the older formal workbook flow: request receipt, common context completion, function-specific data loading, and `successResponse` wrapping.
- Fixed request-sheet column mapping so raw parameter keys now render under `パラメータ名` and Japanese labels render under `項目名`.
- Fixed parameter-tree flattening so nested response rows now render in the correct hierarchy columns inside the workbook.
- Regenerated `output/API設計書-外部データ取込-表示_レスポンス修正版.xlsx` and verified the workbook passes `validate_api_workbook.py`.
- Added MyBatis/XML-derived `処理詳細` blocks for `gaiBuDataTorikomi/show`, covering role-function permission lookup, payment-mode list queries, taikei item lookup, and syugyo taikei master lookup.
- Fixed request/response sheet style extension so rows generated beyond the donor workbook's styled range now inherit the template row style instead of appearing unformatted.
- Verified that request-sheet `L8/M8` still follow the template's original `Kosugi 11pt` metadata style, while response-sheet `L8/M8` remain `Kosugi 9pt` as in the template.
- Regenerated `output/API設計書-外部データ取込-表示_処理詳細SQL版.xlsx` and verified the workbook passes `validate_api_workbook.py`.
- Fixed `APIシーケンス&DFD` DB-row rendering so `gaiBuDataTorikomi/show` no longer packs multiple tables into one `H` cell; DB accesses now expand to one table per row.
- Fixed `レスポンスAPIパラメーター` row normalization so dirty donor rows no longer leak abnormal row heights or borderless styles into generated output.
- Updated the specialized `gaiBuDataTorikomi/show` sequence config to use actual table-level DB accesses such as `subfunctions`, `role_functions`, `taikei_item`, `kyuyo_select`, and `taikei_master`.
- Regenerated `output/API設計書-外部データ取込-表示_修正版v4.xlsx` and verified that row 33 height is normalized and rows 77/78 retain table borders.
- Updated `web-ui-spec-unpacked-20260327/tests/test_build_api_config_from_analysis.py` to match the current SQL-rich `processing_detail` branch structure.
- Verified the targeted API-spec regression suite passes after the sequence/style fixes.
- Added DDL-driven logical table-name lookup for `APIシーケンス&DFD` so `H` now renders `論理名(物理名)` by scanning sibling `db/createtable` and `db/createview` `Crt_*.sql` files inferred from MyBatis mapper paths.
- Normalized `処理詳細` text-cell alignment so generated prose no longer inherits `shrink_to_fit=True`; this keeps cells like `C13` at the same readable size pattern as `C9`.
- Regenerated `output/API設計書-外部データ取込-表示_修正版v5.xlsx` and verified sequence `H` values such as `権限グループ(role_groups)` and `サブ機能(subfunctions)`.
- Normalized the public package/release version back to `0.1.0` for the first GitHub release.
- Added a user-facing `README.md` and updated quickstart/distribution docs so they describe GitHub-hosted install and `docapi self-update`.
- Created a clean public export repo at `C:\Users\ISI202502\Desktop\docapi-tools` with only publishable files:
  `assets/`, `configs/`, `data/`, `docs/`, `scripts/`, `skills/web-ui-spec/`, `tests/`, `pyproject.toml`, `README.md`, `.gitignore`.
- Explicitly excluded local planning/harness/AI-process material from the public repo, including `.planning/`, `harness/`, top-level `AGENTS.md`, temporary outputs, and non-user-facing markdown/docs.
- Added packaged `data/*.sqlite` to `pyproject.toml` package data so glossary-backed UI helpers are not silently dropped from wheels.
- Verified the clean export repo independently with `python -m pytest tests -q`, `python -m pip wheel . --no-deps -w dist_test`, `python -m scripts.docapi_cli release --output-dir dist/release --base-url https://github.com/SevenThRe/docapi-tools/releases/download/v0.1.0 --json`, and isolated-venv install tests against the generated wheel.
- Published the public GitHub repo `https://github.com/SevenThRe/docapi-tools`.
- Published GitHub Release `https://github.com/SevenThRe/docapi-tools/releases/tag/v0.1.0` with wheel, manifest, install script, update script, and README assets.
- Confirmed `release-manifest.json` in the public release points at GitHub release asset URLs so `docapi self-update --manifest <url>` is wired for remote updates.
- Added workbook regression guards for `gaiBuDataTorikomi/show`: sequence `H` labels, non-shrinking `処理詳細` cells, and response-sheet border/row-height regressions are now asserted in tests.
- Reworked `processing_detail` label generation away from field-by-field code wordlists: it now derives Japanese labels from the response contract `item_name` tree and applies lightweight normalization for narrative use.
- Regenerated `output/gaibudatatorikomi_show_api_config_v5.json` and `output/API設計書-外部データ取込-表示_修正版v8.xlsx`; verified `処理詳細` now writes `体系項目一覧を取得する。` and `就業体系列表を取得する。`.
- Added `scripts/extract_project_glossary.py` and `scripts/project_glossary.py` to extract reusable glossary JSON from Socia2026 DDL, Java model comments, and frontend TS/Vue comments.
- Wired `build_api_config_from_analysis.py` and `docapi_cli.py` to accept `--project-glossary`, so deterministic api_config generation can consume an external glossary JSON instead of relying on in-code term overrides.
- Added glossary extraction coverage in `web-ui-spec-unpacked-20260327/tests/test_extract_project_glossary.py` and builder/glossary integration coverage in `web-ui-spec-unpacked-20260327/tests/test_build_api_config_from_analysis.py`.
- Generated `output/project_glossary_socia2026_v1.json` from the real Socia2026 back/front sources.
- Regenerated `output/gaibudatatorikomi_show_api_config_v6.json` and `output/API設計書-外部データ取込-表示_修正版v9.xlsx` using the extracted glossary pipeline; verified workbook pass and key prose/table labels remain correct.
- Upgraded glossary extraction into a first-class CLI command: `docapi glossary --back-root ... --front-root ... -o ...`.
- Added CLI regression coverage for `docapi glossary` in `web-ui-spec-unpacked-20260327/tests/test_docapi_generate_smoke.py`.
- Verified `python -m scripts.docapi_cli glossary ...` against the real Socia2026 codebase; current CLI-produced glossary is `web-ui-spec-unpacked-20260327/output/project_glossary_socia2026_v2.json`.
- Updated `docapi draft` / `docapi generate` so they now auto-materialize `project_glossary.json` inside each run directory when `--project-glossary` is omitted, then feed that artifact into deterministic api_config generation.
- Added CLI smoke coverage to lock the new behavior: generate runs now assert `manifest.artifacts.project_glossary`, `pipeline.project_glossary`, and the run-local glossary artifact; draft runs also assert the same auto-generated glossary behavior without requiring export steps.
- Verified a real `python -m scripts.docapi_cli generate ...` run now emits `project_glossary.json` inside `tmp_docapi_autoglossary/<run-dir>/` and records it in `manifest.json`.
- Added a generic dynamic path-variable expansion layer for Spring controllers with finite string dispatch, so routes such as `/api/{functionId}/show` can now expand into concrete API candidates by statically reading `switch` / string-comparison cases.
- Wired the same expansion logic into `analyze_code.py`, so concrete URLs like `/api/gaibuDataTorikomiSyainKoumoku/show` now resolve back to the real controller instead of losing backend evidence after scan.
- Added fixture-backed regression coverage for dynamic route expansion in `web-ui-spec-unpacked-20260327/tests/test_docapi_scan.py` and `web-ui-spec-unpacked-20260327/tests/test_generate_analysis_artifacts.py`.
- Verified against the real Socia2026 controller that `scan --api /api/gaibuDataTorikomiSyainKoumoku/show` and `find_controller_by_url(...)` now resolve `GaiBuDataTorikomiController.java`.
- Diagnosed the earlier 5-minute apparent hang: it was not a deadlock but a heuristic project-root scope bug. When both `--back-root` and `--front-root` were supplied, analysis root resolution widened to `E:\WorkSpace\socia2026`, causing backend service lookup to recurse across the whole monorepo.
- Fixed heuristic project-root resolution in both `docapi_cli.py` and `analyze_code.py` to prefer the inferred backend project root over the front/back common ancestor.
- Verified the real command `docapi generate --api /api/gaibuDataTorikomiSyainKoumoku/show --back-root ... --front-root ...` now completes normally and emits a valid workbook instead of appearing stuck.
- Upgraded the public `docapi-tools` package to `0.1.1`.
- Reworked the generated `install-docapi.ps1` / `update-docapi.ps1` scripts so Windows users no longer need a preinstalled Python runtime.
- The installer now bootstraps `uv`, provisions a managed runtime under `%USERPROFILE%\.docapi\runtime`, installs `docapi-tools` into that runtime, and creates a `docapi` shim under `%USERPROFILE%\.docapi\bin`.
- Local-manifest installs and updates now prefer an adjacent wheel artifact over the manifest's remote URL, keeping maintainer verification and local release smoke tests deterministic.
- Verified managed-runtime install locally from generated release assets via `install-docapi.ps1 -InstallRoot <temp> -SkipPathUpdate`, then `docapi --version`, `docapi health --json`, and `docapi self-update --check --manifest dist\release\release-manifest.json --json`.
- Published GitHub Release `https://github.com/SevenThRe/docapi-tools/releases/tag/v0.1.1`.
- Tightened `build_api_config_from_analysis.py` for `gaibuDataTorikomi*/show`:
  concrete dynamic URLs such as `/api/gaibuDataTorikomiSyainKoumoku/show` now reuse the specialized gaibudata-show builder instead of falling back to the generic builder.
- Added fail-fast protection for unsupported `gaibuDataTorikomi*/show` concrete function IDs; this API family no longer silently emits generic fallback workbooks.
- Specialized concrete `gaibuDataTorikomiSyainKoumoku/show` output now:
  - uses concrete feature naming `外部データ取込(社員項目)`
  - publishes `API設計書-外部データ取込(社員項目)-表示.xlsx`
  - writes `APIシーケンス&DFD` request communication as physical suffix `show`
  - restores request/response specialized structure instead of generic flattened fallback content
  - narrows `レスポンスAPIパラメーター` to the common response branch required by the 社員項目 variant
  - restores `処理詳細` to the specialized gaibudata path, including common MyBatis/XML blocks plus the 社員項目テンプレート初期化 step
- Added regression coverage for:
  - concrete `gaibuDataTorikomiSyainKoumoku/show` builder specialization
  - fail-fast rejection of unsupported concrete `gaibuDataTorikomi*/show`
  - concrete output naming
  - concrete workbook request/response/sequence/detail cell expectations
- Verified a real Socia2026 generate run now publishes `C:\Users\ISI202502\Desktop\web-ui-spec-upgrade\output\API設計書-外部データ取込(社員項目)-表示.xlsx` and records the published path in the run `export.json`.

## Latest Verified Commands

- `python -m py_compile web-ui-spec/scripts/analyze_code.py web-ui-spec/scripts/generate_from_template.py web-ui-spec/scripts/validate_spec.py`
- `python -m py_compile web-ui-spec-unpacked-20260327/scripts/api_quality_gate.py web-ui-spec-unpacked-20260327/scripts/docapi_cli.py web-ui-spec-unpacked-20260327/scripts/build_api_config_from_analysis.py web-ui-spec-unpacked-20260327/scripts/api_config_schema.py`
- `python -m pytest tests/test_api_quality_gate.py tests/test_build_api_config_from_analysis.py tests/test_docapi_generate_smoke.py`
- `python -m pytest tests\test_api_output_naming.py tests\test_api_quality_gate.py tests\test_build_api_config_from_analysis.py tests\test_docapi_generate_smoke.py`
- `python web-ui-spec-unpacked-20260327/scripts/build_api_config_from_analysis.py analysis_result.json -p web-ui-spec-unpacked-20260327/configs/project_config.json -o output/gaibudatatorikomi_show_api_config.json`
- `python web-ui-spec-unpacked-20260327/scripts/generate_api_spec.py output/gaibudatatorikomi_show_api_config.json -p web-ui-spec-unpacked-20260327/configs/project_config.json`
- `python -m py_compile web-ui-spec-unpacked-20260327/scripts/docapi_cli.py web-ui-spec-unpacked-20260327/scripts/review_api_run.py web-ui-spec-unpacked-20260327/scripts/repair_api_run.py web-ui-spec-unpacked-20260327/scripts/validate_api_workbook.py web-ui-spec-unpacked-20260327/scripts/generate_api_spec.py`
- `python -m pytest web-ui-spec-unpacked-20260327/tests/test_docapi_generate_smoke.py web-ui-spec-unpacked-20260327/tests/test_docapi_review_repair.py web-ui-spec-unpacked-20260327/tests/test_api_workbook_validation.py web-ui-spec-unpacked-20260327/tests/test_api_output_naming.py -q`
- `python -m pytest web-ui-spec-unpacked-20260327/tests -q`
- `python -m web-ui-spec-unpacked-20260327.scripts.docapi_cli generate --path web-ui-spec-unpacked-20260327/tests/fixtures/phase1/back/src/main/java/jp/co/fminc/socia/aplAprList --pick 1 --yes --non-interactive --output-dir tmp_phase34_manual`
- `python -m web-ui-spec-unpacked-20260327.scripts.docapi_cli review --run-dir tmp_phase34_manual/<run-dir>`
- `python -m web-ui-spec-unpacked-20260327.scripts.docapi_cli repair --run-dir tmp_phase34_manual/<run-dir>`
- `python -m py_compile web-ui-spec-unpacked-20260327/scripts/docapi_cli.py web-ui-spec-unpacked-20260327/scripts/runtime_support.py web-ui-spec-unpacked-20260327/scripts/release_tools.py web-ui-spec-unpacked-20260327/scripts/provider_config.py web-ui-spec-unpacked-20260327/scripts/export_api_spec.py`
- `python -m pytest web-ui-spec-unpacked-20260327/tests/test_docapi_distribution.py web-ui-spec-unpacked-20260327/tests/test_docapi_provider_config.py -q`
- `python -m pip wheel . --no-deps -w dist_test`
- `python -m web-ui-spec-unpacked-20260327.scripts.docapi_cli release --output-dir tmp_docapi_release --base-url https://example.com/docapi/v0.2.0 --json`
- `python -m py_compile web-ui-spec-unpacked-20260327/scripts/build_api_config_from_analysis.py web-ui-spec-unpacked-20260327/scripts/generate_api_spec.py web-ui-spec-unpacked-20260327/scripts/api_quality_gate.py`
- `python -m pytest tests/test_build_api_config_from_analysis.py tests/test_api_quality_gate.py tests/test_docapi_generate_smoke.py`
- `python scripts/generate_api_spec.py ..\output\gaibudatatorikomi_show_api_config_v2.json -p configs\project_config.json -o ..\output\API設計書-外部データ取込-表示_レスポンス修正版.xlsx`
- `python scripts/validate_api_workbook.py C:\Users\ISI202502\Desktop\web-ui-spec-upgrade\output\API設計書-外部データ取込-表示_レスポンス修正版.xlsx -o C:\Users\ISI202502\Desktop\web-ui-spec-upgrade\output\API設計書-外部データ取込-表示_レスポンス修正版_validation.json`
- `python -m py_compile web-ui-spec-unpacked-20260327/scripts/build_api_config_from_analysis.py web-ui-spec-unpacked-20260327/scripts/generate_api_spec.py`
- `python scripts/generate_api_spec.py ..\output\gaibudatatorikomi_show_api_config_v3.json -p configs\project_config.json -o ..\output\API設計書-外部データ取込-表示_処理詳細SQL版.xlsx`
- `python scripts/validate_api_workbook.py C:\Users\ISI202502\Desktop\web-ui-spec-upgrade\output\API設計書-外部データ取込-表示_処理詳細SQL版.xlsx -o C:\Users\ISI202502\Desktop\web-ui-spec-upgrade\output\API設計書-外部データ取込-表示_処理詳細SQL版_validation.json`
- `python -m py_compile web-ui-spec-unpacked-20260327/scripts/build_api_config_from_analysis.py web-ui-spec-unpacked-20260327/scripts/generate_api_spec.py`
- `python web-ui-spec-unpacked-20260327/scripts/build_api_config_from_analysis.py analysis_result.json -p web-ui-spec-unpacked-20260327/configs/project_config.json -o output/gaibudatatorikomi_show_api_config_v4.json`
- `python web-ui-spec-unpacked-20260327/scripts/generate_api_spec.py output/gaibudatatorikomi_show_api_config_v4.json -p web-ui-spec-unpacked-20260327/configs/project_config.json -o output/API設計書-外部データ取込-表示_修正版v4.xlsx`
- `python web-ui-spec-unpacked-20260327/scripts/validate_api_workbook.py C:\Users\ISI202502\Desktop\web-ui-spec-upgrade\output\API設計書-外部データ取込-表示_修正版v4.xlsx -o C:\Users\ISI202502\Desktop\web-ui-spec-upgrade\output\API設計書-外部データ取込-表示_修正版v4_validation.json`
- `python -m pytest web-ui-spec-unpacked-20260327/tests/test_build_api_config_from_analysis.py web-ui-spec-unpacked-20260327/tests/test_docapi_generate_smoke.py web-ui-spec-unpacked-20260327/tests/test_api_workbook_validation.py -q`
- `powershell -File C:\Users\ISI202502\.codex\scripts\skills-routing-audit.ps1`
- `powershell -File scripts/init-harness.ps1`
- `python C:\Users\ISI202502\.codex\skills\.system\skill-creator\scripts\quick_validate.py skills\docapi-batch-runner`
- `rg -n "Coordinator|Planner|Writer|Trust Gate|Quality Gate|Harness Recorder|Feedback Collector|Feedback Classifier|batch-plan.json|batch-execution-state.json|repair_report.json|review_findings.json" docs/ai-team-workflow.md skills/docapi-batch-runner/references/ai-team-role-contracts.md`
- `python skills\docapi-batch-runner\scripts\ingest_docapi_feedback.py --run-dir tmp_cli_runs\phase9\20260408-072855_post_api_aplaprlist_show --sheet "APIシーケンス&DFD" --cell C10 --issue-type naming --severity high --scope family --actual "表示" --expected "申請一覧表示API" --comment "Header title is too generic for this API family" --output tmp_cli_runs\phase11-feedback-record.json`
- `python skills\docapi-batch-runner\scripts\classify_docapi_feedback.py tmp_cli_runs\phase11-feedback-record.json --output tmp_cli_runs\phase11-feedback-classification.json --format json`
- `python -m py_compile skills\docapi-batch-runner\scripts\ingest_docapi_feedback.py skills\docapi-batch-runner\scripts\classify_docapi_feedback.py`
- `node C:\Users\ISI202502\.codex\get-shit-done\bin\gsd-tools.cjs phase complete 10`
- `node C:\Users\ISI202502\.codex\get-shit-done\bin\gsd-tools.cjs phase complete 11`
- `node C:\Users\ISI202502\.codex\get-shit-done\bin\gsd-tools.cjs init new-milestone`
- `node C:\Users\ISI202502\.codex\get-shit-done\bin\gsd-tools.cjs milestone complete v0.2 --name "CLI Distribution & Hot Update"`
- `python -m py_compile web-ui-spec-unpacked-20260327/scripts/generate_api_spec.py`
- `python web-ui-spec-unpacked-20260327/scripts/generate_api_spec.py output/gaibudatatorikomi_show_api_config_v4.json -p web-ui-spec-unpacked-20260327/configs/project_config.json -o output/API設計書-外部データ取込-表示_修正版v5.xlsx`
- `python web-ui-spec-unpacked-20260327/scripts/validate_api_workbook.py output/API設計書-外部データ取込-表示_修正版v5.xlsx -o output/API設計書-外部データ取込-表示_修正版v5_validation.json`
- `python -m pytest C:\Users\ISI202502\Desktop\web-ui-spec-upgrade\web-ui-spec-unpacked-20260327\tests\test_docapi_distribution.py -q`
- `python -m pytest C:\Users\ISI202502\Desktop\web-ui-spec-upgrade\web-ui-spec-unpacked-20260327\tests -q`
- `python -m pytest tests -q`
- `python -m pip wheel . --no-deps -w dist_test`
- `python -m scripts.docapi_cli release --output-dir dist\release --base-url https://github.com/SevenThRe/docapi-tools/releases/download/v0.1.0 --json`
- isolated venv install from `dist\release\docapi_tools-0.1.0-py3-none-any.whl`, plus `docapi --version`, `docapi health --json`, and `docapi self-update --check --manifest dist\release\release-manifest.json --json`
- `gh repo create SevenThRe/docapi-tools --public --source . --remote origin --push --description "Deterministic API spec tooling for Japanese Excel-based design workbooks"` then `gh auth setup-git` + `git push -u origin main`
- `gh release create v0.1.0 <wheel> <manifest> <install-script> <update-script> <README.txt> --title "v0.1.0" --target main`
- `python -m pytest web-ui-spec-unpacked-20260327/tests/test_build_api_config_from_analysis.py web-ui-spec-unpacked-20260327/tests/test_api_workbook_validation.py -q`
- `python web-ui-spec-unpacked-20260327/scripts/build_api_config_from_analysis.py analysis_result.json -p web-ui-spec-unpacked-20260327/configs/project_config.json -o output/gaibudatatorikomi_show_api_config_v5.json`
- `python web-ui-spec-unpacked-20260327/scripts/generate_api_spec.py output/gaibudatatorikomi_show_api_config_v5.json -p web-ui-spec-unpacked-20260327/configs/project_config.json -o output/API設計書-外部データ取込-表示_修正版v8.xlsx`
- `python web-ui-spec-unpacked-20260327/scripts/validate_api_workbook.py C:\Users\ISI202502\Desktop\web-ui-spec-upgrade\output\API設計書-外部データ取込-表示_修正版v8.xlsx -o C:\Users\ISI202502\Desktop\web-ui-spec-upgrade\output\API設計書-外部データ取込-表示_修正版v8_validation.json`
- `python -m py_compile web-ui-spec-unpacked-20260327/scripts/project_glossary.py web-ui-spec-unpacked-20260327/scripts/extract_project_glossary.py web-ui-spec-unpacked-20260327/scripts/build_api_config_from_analysis.py web-ui-spec-unpacked-20260327/scripts/docapi_cli.py`
- `python -m pytest web-ui-spec-unpacked-20260327/tests/test_extract_project_glossary.py web-ui-spec-unpacked-20260327/tests/test_build_api_config_from_analysis.py web-ui-spec-unpacked-20260327/tests/test_api_workbook_validation.py -q`
- `python web-ui-spec-unpacked-20260327/scripts/extract_project_glossary.py --back-root E:\WorkSpace\socia2026\back\back\src\main\java --front-root E:\WorkSpace\socia2026\front\front\src -o output\project_glossary_socia2026_v1.json`
- `python web-ui-spec-unpacked-20260327/scripts/build_api_config_from_analysis.py analysis_result.json -p web-ui-spec-unpacked-20260327/configs/project_config.json --project-glossary output/project_glossary_socia2026_v1.json -o output/gaibudatatorikomi_show_api_config_v6.json`
- `python web-ui-spec-unpacked-20260327/scripts/generate_api_spec.py output/gaibudatatorikomi_show_api_config_v6.json -p web-ui-spec-unpacked-20260327/configs/project_config.json -o output/API設計書-外部データ取込-表示_修正版v9.xlsx`
- `python web-ui-spec-unpacked-20260327/scripts/validate_api_workbook.py C:\Users\ISI202502\Desktop\web-ui-spec-upgrade\output\API設計書-外部データ取込-表示_修正版v9.xlsx -o C:\Users\ISI202502\Desktop\web-ui-spec-upgrade\output\API設計書-外部データ取込-表示_修正版v9_validation.json`
- `python -m py_compile web-ui-spec-unpacked-20260327/scripts/docapi_cli.py`
- `python -m pytest web-ui-spec-unpacked-20260327/tests/test_docapi_generate_smoke.py web-ui-spec-unpacked-20260327/tests/test_extract_project_glossary.py web-ui-spec-unpacked-20260327/tests/test_build_api_config_from_analysis.py web-ui-spec-unpacked-20260327/tests/test_api_workbook_validation.py -q`
- `python -m scripts.docapi_cli glossary --back-root E:\WorkSpace\socia2026\back\back\src\main\java --front-root E:\WorkSpace\socia2026\front\front\src -o output\project_glossary_socia2026_v2.json`
- `python -m py_compile web-ui-spec-unpacked-20260327/scripts/docapi_cli.py web-ui-spec-unpacked-20260327/tests/test_docapi_generate_smoke.py`
- `python -m pytest web-ui-spec-unpacked-20260327/tests/test_docapi_generate_smoke.py web-ui-spec-unpacked-20260327/tests/test_extract_project_glossary.py web-ui-spec-unpacked-20260327/tests/test_build_api_config_from_analysis.py web-ui-spec-unpacked-20260327/tests/test_api_workbook_validation.py -q`
- `python -m scripts.docapi_cli generate --path C:\Users\ISI202502\Desktop\web-ui-spec-upgrade\web-ui-spec-unpacked-20260327\tests\fixtures\phase1\back\src\main\java\jp\co\fminc\socia\aplAprList --pick 1 --yes --non-interactive --output-dir C:\Users\ISI202502\Desktop\web-ui-spec-upgrade\tmp_docapi_autoglossary`
- `python -m py_compile web-ui-spec-unpacked-20260327/scripts/extract_api_inventory.py web-ui-spec-unpacked-20260327/scripts/analyze_code.py web-ui-spec-unpacked-20260327/tests/test_docapi_scan.py web-ui-spec-unpacked-20260327/tests/test_generate_analysis_artifacts.py`
- `python -m pytest web-ui-spec-unpacked-20260327/tests/test_docapi_scan.py web-ui-spec-unpacked-20260327/tests/test_generate_analysis_artifacts.py web-ui-spec-unpacked-20260327/tests/test_docapi_generate_smoke.py -q`
- `python -m scripts.docapi_cli scan --api /api/gaibuDataTorikomiSyainKoumoku/show --back-root E:\WorkSpace\socia2026\back\back\src\main\java --front-root E:\WorkSpace\socia2026\front\front\src --non-interactive --output-dir C:\Users\ISI202502\Desktop\web-ui-spec-upgrade\tmp_scan_gaibu_api_exact_v2`
- `python -m scripts.docapi_cli scan --api /api/{functionId}/show --back-root E:\WorkSpace\socia2026\back\back\src\main\java --front-root E:\WorkSpace\socia2026\front\front\src --non-interactive --output-dir C:\Users\ISI202502\Desktop\web-ui-spec-upgrade\tmp_scan_gaibu_api_template_v2`
- `python -c "from scripts.analyze_code import find_controller_by_url, extract_controller_endpoints; ..."` against the real Socia2026 `GaiBuDataTorikomiController.java`
- timed profile log + faulthandler stack against `/api/gaibuDataTorikomiSyainKoumoku/show`, which showed the timeout inside `analyze_code.py find_service_from_controller()` recursive glob under an over-broad project root
- `python -m py_compile web-ui-spec-unpacked-20260327/scripts/docapi_cli.py web-ui-spec-unpacked-20260327/scripts/analyze_code.py web-ui-spec-unpacked-20260327/tests/test_generate_analysis_artifacts.py`
- `python -m pytest web-ui-spec-unpacked-20260327/tests/test_docapi_scan.py web-ui-spec-unpacked-20260327/tests/test_generate_analysis_artifacts.py web-ui-spec-unpacked-20260327/tests/test_docapi_generate_smoke.py -q`
- `python -m scripts.docapi_cli generate --api /api/gaibuDataTorikomiSyainKoumoku/show --back-root E:\WorkSpace\socia2026\back\back\src\main\java --front-root E:\WorkSpace\socia2026\front\front\src --yes --non-interactive --quality-gate off --output-dir C:\Users\ISI202502\Desktop\web-ui-spec-upgrade\tmp_generate_gaibu_syaink_show_withfront_fixed`
- `python -m py_compile scripts\release_tools.py scripts\runtime_support.py scripts\docapi_cli.py`
- `python -m pytest tests\test_docapi_distribution.py -q`
- `python -m pytest tests -q`
- `python -m scripts.docapi_cli release --output-dir dist\release --base-url https://github.com/SevenThRe/docapi-tools/releases/download/v0.1.1 --json`
- `powershell -ExecutionPolicy Bypass -File dist\release\install-docapi.ps1 -InstallRoot <temp> -SkipPathUpdate`
- `<temp>\bin\docapi.cmd --version`
- `<temp>\bin\docapi.cmd health --json`
- `<temp>\bin\docapi.cmd self-update --check --manifest dist\release\release-manifest.json --json`
- `git push origin main`
- `gh release create v0.1.1 <wheel> <manifest> <install-script> <update-script> <README.txt> --title "v0.1.1" --target main`
- `python -m py_compile web-ui-spec-unpacked-20260327/scripts/build_api_config_from_analysis.py web-ui-spec-unpacked-20260327/tests/test_build_api_config_from_analysis.py web-ui-spec-unpacked-20260327/tests/test_api_output_naming.py web-ui-spec-unpacked-20260327/tests/test_api_workbook_validation.py`
- `python -m pytest web-ui-spec-unpacked-20260327/tests/test_build_api_config_from_analysis.py web-ui-spec-unpacked-20260327/tests/test_api_output_naming.py web-ui-spec-unpacked-20260327/tests/test_api_workbook_validation.py -q`
- `python -m scripts.docapi_cli generate --api /api/gaibuDataTorikomiSyainKoumoku/show --back-root E:\WorkSpace\socia2026\back\back\src\main\java --front-root E:\WorkSpace\socia2026\front\front\src --yes --non-interactive --quality-gate off --output-dir C:\Users\ISI202502\Desktop\web-ui-spec-upgrade\output`
- `python -m py_compile web-ui-spec-unpacked-20260327\scripts\build_api_config_from_analysis.py web-ui-spec-unpacked-20260327\scripts\generate_api_spec.py web-ui-spec-unpacked-20260327\tests\test_build_api_config_from_analysis.py web-ui-spec-unpacked-20260327\tests\test_api_workbook_validation.py web-ui-spec-unpacked-20260327\tests\test_api_output_naming.py`
- `python -m pytest web-ui-spec-unpacked-20260327\tests\test_build_api_config_from_analysis.py web-ui-spec-unpacked-20260327\tests\test_api_workbook_validation.py web-ui-spec-unpacked-20260327\tests\test_api_output_naming.py -q`
- `python -m scripts.docapi_cli generate --api /api/gaibuDataTorikomiSyainKoumoku/show --back-root E:\WorkSpace\socia2026\back\back\src\main\java --front-root E:\WorkSpace\socia2026\front\front\src --yes --non-interactive --quality-gate off --output-dir C:\Users\ISI202502\Desktop\web-ui-spec-upgrade\output`
- `python -m py_compile web-ui-spec-unpacked-20260327\scripts\api_gate.py web-ui-spec-unpacked-20260327\scripts\docapi_cli.py web-ui-spec-unpacked-20260327\tests\test_docapi_gates.py`
- `python C:\Users\ISI202502\.codex\skills\.system\skill-creator\scripts\quick_validate.py web-ui-spec-unpacked-20260327\skills\api-spec-gate-trust`
- `python C:\Users\ISI202502\.codex\skills\.system\skill-creator\scripts\quick_validate.py web-ui-spec-unpacked-20260327\skills\api-spec-gate-quality`
- `python -m pytest web-ui-spec-unpacked-20260327\tests\test_docapi_gates.py web-ui-spec-unpacked-20260327\tests\test_docapi_review_repair.py web-ui-spec-unpacked-20260327\tests\test_docapi_provider_config.py -q`
- `python -m pytest web-ui-spec-unpacked-20260327\tests\test_api_quality_gate.py web-ui-spec-unpacked-20260327\tests\test_docapi_gates.py -q`
- `python -m scripts.docapi_cli approve --run-dir C:\Users\ISI202502\Desktop\web-ui-spec-upgrade\output\20260408-054624_post_api_gaibudatatorikomisyainkoumoku_show`
- `python -m scripts.docapi_cli postcheck --run-dir C:\Users\ISI202502\Desktop\web-ui-spec-upgrade\output\20260408-054624_post_api_gaibudatatorikomisyainkoumoku_show`
- `python -m py_compile web-ui-spec-unpacked-20260327\scripts\providers\openai_provider.py web-ui-spec-unpacked-20260327\scripts\provider_runtime.py web-ui-spec-unpacked-20260327\scripts\provider_config.py web-ui-spec-unpacked-20260327\scripts\docapi_cli.py web-ui-spec-unpacked-20260327\scripts\api_gate.py web-ui-spec-unpacked-20260327\tests\test_docapi_ollama_provider.py web-ui-spec-unpacked-20260327\tests\test_docapi_provider_config.py`
- `python -m pytest web-ui-spec-unpacked-20260327\tests\test_docapi_ollama_provider.py web-ui-spec-unpacked-20260327\tests\test_docapi_provider_config.py web-ui-spec-unpacked-20260327\tests\test_docapi_gates.py -q`
- `python -m scripts.docapi_cli generate --api /api/gaibuDataTorikomiSyainKoumoku/show --back-root E:\WorkSpace\socia2026\back\back\src\main\java --front-root E:\WorkSpace\socia2026\front\front\src --yes --non-interactive --quality-gate off --ai-gate report --output-dir C:\Users\ISI202502\Desktop\web-ui-spec-upgrade\output`
- `python C:\Users\ISI202502\.codex\skills\.system\skill-creator\scripts\init_skill.py docapi-batch-runner --path C:\Users\ISI202502\Desktop\web-ui-spec-upgrade\skills --resources scripts,references --interface display_name="DocAPI Batch Runner" --interface short_description="Plan and run batched docapi generation workflows." --interface default_prompt="Use $docapi-batch-runner to batch-generate API spec runs and summarize the results."`
- `python C:\Users\ISI202502\.codex\skills\.system\skill-creator\scripts\quick_validate.py skills\docapi-batch-runner`
- `python skills\docapi-batch-runner\scripts\summarize_docapi_batch.py output --output-json output\batch-summary.json`
- `python -m py_compile skills\docapi-batch-runner\scripts\plan_docapi_batch.py skills\docapi-batch-runner\scripts\summarize_docapi_batch.py`
- `python skills\docapi-batch-runner\scripts\plan_docapi_batch.py --target "api:/api/gaibuDataTorikomiSyainKoumoku/show" --target "package:jp.co.fminc.socia.aplAprList" --back-root E:\WorkSpace\socia2026\back\back\src\main\java --front-root E:\WorkSpace\socia2026\front\front\src --output-dir output --output-json output\batch-plan-inline.json --output-ps1 output\batch-plan-inline.ps1`
- `python skills\docapi-batch-runner\scripts\plan_docapi_batch.py --targets-file tmp_docapi_targets.txt --back-root E:\WorkSpace\socia2026\back\back\src\main\java --front-root E:\WorkSpace\socia2026\front\front\src --output-dir output --output-json output\batch-plan-file.json --format json`
- `powershell -File scripts\init-harness.ps1`

## Current Risks

- API-spec generation still lives primarily in `web-ui-spec-unpacked-20260327/` and should be treated as reference-only until promoted intentionally.
- The existing `web-ui-spec` skill is repo-local source, not a globally installed Codex skill.
- `openpyxl` still emits print-area warnings for reference workbook defined names; they are currently non-blocking but noisy.
- Release artifacts are generated locally; an actual hosted distribution endpoint is still needed for real remote one-liner install/update.
- Direct `pip install` from GitHub release URLs timed out from the current environment during final remote verification, so remote accessibility was confirmed by release publication/asset listing rather than a successful end-to-end download from this machine.
- Remote install/update still depend on GitHub asset reachability from the user's network; this machine can publish releases reliably, but direct GitHub asset HTTP checks remain intermittently slow here.

## Next Useful Moves

- Decide whether to promote the API-spec pipeline into the primary `web-ui-spec/` package.
- Add batch/parallel orchestration for multiple API runs now that single-run review/repair is stable.
- Decide whether to keep GitHub Releases as the long-term distribution channel or later move to PyPI / a dedicated artifact host.
- Decide whether to pin the `uv` bootstrap URL to a fixed release instead of `releases/latest`.
- If global auto-discovery is needed, install the new harness skill into `~/.codex/skills` from this repo source.
