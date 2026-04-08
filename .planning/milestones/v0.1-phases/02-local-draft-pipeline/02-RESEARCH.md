# Phase 2: Local Draft Pipeline - Research

**Date:** 2026-04-07  
**Phase:** 02-local-draft-pipeline  
**Question answered:** What do I need to know to PLAN this phase well?

This research is grounded in the current repo contents under:
- `.planning/` (Phase 1 artifact contracts + roadmap + requirements)
- `web-ui-spec-unpacked-20260327/scripts/` (current deterministic CLI + generators)
- `web-ui-spec-unpacked-20260327/docs/` (cross-machine quickstart)
- `web-ui-spec-unpacked-20260327/tests/` (locked Phase 1 behaviors)

Phase 2 must satisfy: **PIPE-04**, **LLM-01**, **LLM-02**, **LLM-03**.

---

## Executive Findings (Plan Inputs)

1. **The “one-click pipeline” already exists up to `api_config.json`**, because `docapi generate` is currently wired to the deterministic draft stage. The missing Phase 2 piece for PIPE-04 is an explicit **export step that produces a workbook** (`.xlsx`) and records it as a run artifact without breaking the Phase 1 run-directory contract.

2. **Excel generation is already implemented and mature**, via `scripts/generate_api_spec.py`. Phase 2 should integrate it into the CLI rather than re-implementing export logic. The integration questions you must answer in the plan:
   - how to resolve template path, project config path, and output naming deterministically/cross-machine
   - where the workbook is written (inside run dir vs. alongside run dirs)
   - what minimal validation is required to consider export “successful”

3. **Packaging/installability is currently a real blocker for cross-machine use**:
   - `pyproject.toml` declares *no dependencies*, but `generate_api_spec.py` imports `openpyxl`.
   - Templates live under `assets/` and defaults under `configs/`, but only the `scripts` package is declared in setuptools, so a wheel install is unlikely to contain needed non-Python files.
   Phase 2 planning must decide whether “cross-machine” means “another dev with a repo checkout (editable install)” vs. “pip-installed wheel”.

4. **There is already an LLM-adjacent seam: `analysis.json` includes `llm_context_files`** (a prioritized file list intended for LLM context). Phase 2 can leverage this to build auditable prompts without inventing a new “what files should I send” heuristic.

5. **Provider abstraction should be introduced now, but the “review/repair” behavior can remain thin**:
   - Phase 3 owns structured review/repair loops.
   - Phase 2 still must satisfy LLM-01/03 by making provider configuration pluggable and storing prompts/responses/decisions as artifacts, even if the actual model usage is “draft enhancement” only.

---

## Current Reality Check (What’s Here Today)

### The Phase 1 CLI Contract (What Phase 2 Must Not Break)

The `docapi` console entrypoint is `scripts.docapi_cli:main` (from `pyproject.toml`).

Current CLI subcommands:
- `docapi scan`
- `docapi analyze`
- `docapi draft`
- `docapi generate`

Current behavior:
- `generate` is routed to the same implementation as `draft` (`run_draft_stage`), and currently produces only:
  - `scan.json`
  - `analysis.json`
  - `api_config.json`
  - `manifest.json`

Run directory contract (locked by tests):
- A run directory name is built from `started_at` timestamp + sanitized API id.
- `manifest.json` schema currently includes:
  - `input_mode`, `selected_api`, `selected_index`
  - `tool_version`, `started_at`, `completed_at`
  - `artifacts` (a dict of artifact filenames)
  - `warnings` (scan warnings plus config validation warnings)
  - `engine`
- `resolve_output_root` is currently:
  - `--output-dir` if provided
  - otherwise `Path.cwd()`

Implication for Phase 2 planning:
- Additive changes are safe: tests do not assert manifest equality, only specific keys and artifact existence.
- Removing or renaming the four existing artifacts will break Phase 1 tests and will cause downstream drift.

### Excel Export Capability (Already Implemented)

`scripts/generate_api_spec.py`:
- consumes `api_config.json`
- merges `configs/project_config.json` defaults into `cover`
- resolves the template from:
  - `project_config.template_paths.api_spec` or
  - fallback to `assets/api_template_clean.xlsx`
- chooses output filename with `build_default_output_name(config)`:
  - prefers `build_output_name_from_progress_workbook(config)` if `progress_lookup` is present
  - otherwise uses `cover.spec_no` and `cover.api_name`

Important: the generator is not currently structured as a library API; it is a CLI script with a big implementation body, but Phase 2 can still integrate it by importing functions/classes or by invoking it as a module/subprocess.

### Test Baseline (What Phase 2 Should Extend)

Existing tests relevant to Phase 2:
- `tests/test_docapi_generate_smoke.py` asserts `docapi generate` writes the 4 artifacts and exits 0.
- `tests/test_generate_analysis_artifacts.py` asserts run directories + manifest/analysis content, and multi-pick behavior (`--pick 1,2` makes 2 run dirs).

Phase 2 needs new tests for workbook export, but should preserve these baseline expectations.

---

## Phase 2 Requirements Interpreted As Concrete Deliverables

### PIPE-04: Single CLI Workflow to an API Workbook

Minimum viable interpretation aligned with current code:
- `docapi generate` runs:
  1. scan (build candidates)
  2. select (interactive or `--pick/--yes/--non-interactive`)
  3. analyze (write `analysis.json`)
  4. deterministic draft (write `api_config.json`, validate)
  5. export workbook (write `*.xlsx`)

Key planning decision:
- Do we keep `generate` as “end-to-end” and add a separate `export` command for debugging?
  - Phase 2 context suggests “keep stage commands available” and productize `generate`.
  - Plan should likely add `docapi export --run-dir <dir>` or `docapi export --config <api_config.json>` as a maintenance path, but PIPE-04 can be satisfied by `generate` alone.

### LLM-02: Deterministic No-Model Mode

This should be the default-safe mode:
- scan/analyze/draft/export must run with zero LLM dependencies
- the absence of provider configuration should not break `docapi generate`

Planning implication:
- Provider integration must be **opt-in** and should not be required for the end-to-end export.

### LLM-01 + LLM-03: Pluggable Provider + Auditable Prompts/Responses/Decisions

Phase 2 needs the provider framework and audit artifacts, even if the “AI behavior” is minimal.

Concrete “Phase 2 level” usage target:
- `docapi generate ... --provider ollama` (or config default) will:
  - generate a baseline `api_config.json` deterministically
  - optionally create an enhanced draft (e.g., fill missing descriptions, add overview prose, repair “empty description” fields)
  - store:
    - prompts (inputs)
    - responses (raw model outputs)
    - a machine-readable decision record that explains what was applied to the config and why

Phase 3 can deepen this into formal review findings and safe repair loops.

---

## Provider Abstraction Options (What To Decide Before Planning)

### Option A: Minimal Interface + JSON Config (Recommended for Phase 2)

Define a small internal interface:
- `Provider.generate_text(prompt, *, model, temperature, ...) -> ProviderResult`
- `ProviderResult` includes:
  - `text`
  - `usage` (optional)
  - `raw` (provider-native payload for audit)

Benefits:
- keeps `docapi` pipeline decoupled from Ollama specifics
- supports “null provider” cleanly (no-model mode)
- easy to test with a fake provider

### Option B: “OpenAI-Compatible” Abstraction

Treat providers as OpenAI-compatible chat completion endpoints (many local stacks emulate this).

Benefits:
- easier to add more providers later

Costs:
- adds complexity now (messages schema, tool calling, etc.)
- likely introduces more dependencies and more drift risk in Phase 2

### Option C: Subprocess-Based Provider Calls

Invoke local models via CLI (e.g., `ollama run ...`) and capture stdout.

Benefits:
- fewer Python HTTP dependencies

Costs:
- harder to make robust, slower, OS-specific quoting issues
- harder to record rich response metadata

Phase 2 context explicitly calls out Ollama compatibility; Option A with direct HTTP calls to Ollama is typically the least fragile.

---

## Local Model (Ollama) Integration Reality

Ollama integration planning must answer:
- how to detect “ollama is running” vs. “ollama not installed”
- default base URL (commonly `http://127.0.0.1:11434`)
- model name configuration (e.g., `llama3.1`, `qwen2.5`, etc.)
- request timeouts and max token behavior to avoid hangs

Because LLM-02 requires no-model mode to work deterministically, failures to reach Ollama must:
- either hard-fail only when provider mode is explicitly requested
- or degrade to deterministic mode with a clear warning (explicitly recorded in audit artifacts)

---

## Audit Artifact Design (What “Auditable” Should Mean in This Repo)

Phase 1 already uses “run directory per API” with a `manifest.json` index. Phase 2 should extend this model.

### Suggested Artifact Additions (Run Directory)

Add new files under each run directory, keeping existing files untouched:
- `api_spec.xlsx` (or a stable name like `api_workbook.xlsx`)
- `export.json` (metadata about export step):
  - generator version, template path, output filename, timestamps
  - optional workbook SHA256 for reproducibility checks
- `audit.jsonl` (append-only events):
  - `scan_start`, `scan_complete`, `analysis_complete`, `draft_complete`, `export_complete`
  - provider events: `llm_prompt`, `llm_response`, `llm_apply_patch`

Provider artifacts (if provider enabled):
- `llm/prompts/<stage>.md` (or `.json` if structured)
- `llm/responses/<stage>.json` (raw provider payload)
- `llm/decisions/<stage>.json` (what was applied to `api_config.json`, and what was refused)

### Manifest Extensions (Additive)

Extend `manifest.json` with optional keys rather than changing existing ones:
- `artifacts.api_spec` (filename)
- `provider` (effective provider id, model name, base URL)
- `pipeline` (which stages executed, and which were skipped)

This approach preserves Phase 1 test expectations while enabling Phase 2 to be self-describing and auditable.

---

## Export Integration: Library Call vs Subprocess

### Import-and-Call (Preferred if Refactoring Is Acceptable)

Refactor `generate_api_spec.py` to expose a function such as:
- `generate_api_workbook(config: dict, *, project_config_path, template_path, output_path) -> Path`

Pros:
- easy to call from `docapi_cli` without shelling out
- easier to capture structured metadata for `export.json`

Cons:
- refactor risk in a large file
- may require careful test additions to avoid regressions

### Subprocess Invocation (Lower Refactor Risk)

Call:
- `python -m scripts.generate_api_spec <api_config.json> -p <project_config.json> -o <output.xlsx>`

Pros:
- minimal changes to generator script

Cons:
- harder to capture structured errors
- environment must have all dependencies installed

Planning suggestion:
- Use subprocess first if the phase goal is speed and minimal regression risk.
- Consider a follow-up refactor once PIPE-04 is proven and tests are added.

---

## Installability and Cross-Machine Considerations (Must Decide Up Front)

The Phase 2 context explicitly requires cross-machine usability. In this repo, that breaks down into:

### 1. Dependencies

Current state:
- `pyproject.toml` does not declare runtime dependencies.
- Export requires `openpyxl`.

Phase 2 plan must include:
- adding `[project.dependencies]` entries required for the default pipeline
- pinning strategy (minimum versions vs. tested versions)

### 2. Non-Python Assets (Templates, Config Defaults)

Current state:
- templates under `assets/`
- default project config under `configs/project_config.json`
- packaging declares only `packages = ["scripts"]`

If Phase 2 expects “install via wheel”, the plan must include:
- packaging `assets/*.xlsx` and `configs/*.json` into the distribution
- ensuring `generate_api_spec.py` can locate those files from an installed package, not just from a repo checkout

If Phase 2 expects “repo checkout + editable install”, the plan can keep filesystem-relative paths but must:
- document them clearly
- avoid hardcoding absolute paths

### 3. CLI Discoverability on Windows

The quickstart already documents PATH recovery for user Scripts directory. Phase 2 should ensure:
- docs are updated to reflect that `generate` now outputs `.xlsx`
- any new config file path is not Windows-hostile (avoid deep nested default under roaming profiles unless intentional)

---

## Implementation Slices (Recommended Phase 2 Decomposition)

These slices are “plan-ready” and map directly to the Phase 2 success criteria.

1. **Export Stage Integration (PIPE-04 core)**
   - Extend `docapi generate` to create `api_spec.xlsx` in each run directory.
   - Update `manifest.json` additively to include the workbook artifact.
   - Decide output naming: stable `api_spec.xlsx` vs generator default naming.

2. **Export Validation (minimal)**
   - At minimum: assert output file exists and is a readable workbook (open with `openpyxl.load_workbook`).
   - Optionally: verify required sheet names exist.

3. **Provider Config Skeleton (LLM-01 + LLM-02)**
   - Introduce a provider config file and CLI flags to select provider.
   - Ensure default pipeline remains provider-free.

4. **Ollama Provider Implementation (LLM-01)**
   - Implement a minimal HTTP client for Ollama.
   - Add a single “enhance draft” stage (even if conservative).

5. **Audit Artifacts (LLM-03)**
   - Persist prompts/responses/decisions to local run artifacts.
   - Extend `manifest.json` with effective provider settings and stage list.

6. **Packaging / Installability Hardening**
   - Add dependencies.
   - Decide and implement asset inclusion strategy appropriate to the distribution mode.
   - Update docs to reflect the new one-command outcome.

---

## Risks and Non-Obvious Failure Modes (Plan Must Mitigate)

- **Hidden dependency failures**: export will fail on machines without `openpyxl` unless dependencies are declared and installed.
- **Asset path breakage**: template discovery works in a repo checkout, but may break for packaged installs unless assets are included and resolved via package resources.
- **Run directory proliferation**: multi-pick runs generate multiple run dirs; export step must avoid naming collisions and should not write all workbooks to a shared folder unless intentionally designed.
- **Non-deterministic outputs**: dates and timestamps are part of output; “deterministic” likely means “no AI required”, not byte-for-byte reproducible.
- **Provider hangs**: local model calls can hang; timeouts and clear error reporting are mandatory.
- **Audit bloat**: storing full file contents in prompts is dangerous. Prefer storing file paths + small excerpts, and keep a strict prompt-size budget.

---

## Test Strategy (What To Add In Phase 2 Plan)

Recommended layers:

1. **CLI integration test for workbook export**
   - Extend `test_docapi_generate_smoke.py` to assert:
     - workbook exists in run directory
     - workbook is loadable
     - (optional) required sheet names exist

2. **Unit test for export helper**
   - If export is factored into a helper function/module, test it with a fixture `api_config.json`.

3. **Provider tests with a fake provider**
   - Ensure no-model mode is default and stable.
   - Ensure provider mode writes audit artifacts even if provider returns a stub response.

4. **Failure-path tests**
   - Explicit provider requested but not reachable should:
     - fail fast with clear error in non-interactive mode
     - still write a manifest/audit event explaining the failure (if feasible without partial corruption)

---

## Validation Architecture

This repo already treats validation as a first-class stage for UI workbooks (`validate_spec.py`) and for config JSON (UI: `config_schema.py`, API: `api_config_schema.py`).

For Phase 2, a pragmatic validation architecture is:

- **Stage: draft**
  - validate `api_config.json` structurally using `scripts/api_config_schema.validate_api_config`
  - record warnings into `manifest.json` (already implemented)

- **Stage: export**
  - validate “workbook exists and is readable” (openpyxl load)
  - optionally validate sheet set:
    - `表紙`
    - `処理概要`
    - `APIシーケンス&DFD`
    - `リクエストAPIパラメーター`
    - `レスポンスAPIパラメーター`
    - `処理詳細`
    - `改定履歴`
  - emit a machine-readable `export.json` report similar in spirit to `validate_spec.py` output (pass/fail + issues)

- **Stage: provider**
  - validate “prompt/response artifacts exist” when provider is enabled
  - validate “applied changes are limited to allowed config fields” (even if Phase 3 formalizes this later)

This keeps validation local-first, deterministic, and compatible with the existing pipeline.

---

## Sources Consulted (Repo Files)

- `.planning/phases/02-local-draft-pipeline/02-CONTEXT.md`
- `.planning/phases/01-api-scan-entry/01-CONTEXT.md`
- `.planning/phases/01-api-scan-entry/01-RESEARCH.md` (for established artifact/validation patterns)
- `.planning/REQUIREMENTS.md` (PIPE-04, LLM-01/02/03)
- `.planning/STATE.md` (Phase 1 completion + current artifact contracts)
- `.planning/ROADMAP.md` (Phase 2 success criteria)
- `web-ui-spec-unpacked-20260327/scripts/docapi_cli.py` (run dir + manifest contract; `generate` currently stops at config)
- `web-ui-spec-unpacked-20260327/scripts/build_api_config_from_analysis.py` (deterministic config builder)
- `web-ui-spec-unpacked-20260327/scripts/api_config_schema.py` (API config structural validation)
- `web-ui-spec-unpacked-20260327/scripts/generate_api_spec.py` (Excel generator + template/config lookup + naming)
- `web-ui-spec-unpacked-20260327/configs/project_config.json` (project metadata defaults + template paths)
- `web-ui-spec-unpacked-20260327/docs/docapi-cli-quickstart.md` (cross-machine install/run assumptions)
- `web-ui-spec-unpacked-20260327/commands/docapi.md` (historical command expectations)
- `web-ui-spec-unpacked-20260327/tests/test_docapi_generate_smoke.py` (Phase 1 generate artifacts expectation)
- `web-ui-spec-unpacked-20260327/tests/test_generate_analysis_artifacts.py` (multi-pick, manifest assertions)
- `web-ui-spec-unpacked-20260327/scripts/analyze_code.py` (`llm_context_files` seam for provider prompt construction)

