# Phase 1: API Scan Entry - Research

**Date:** 2026-04-07  
**Phase:** 01-api-scan-entry  
**Question answered:** What do I need to know to PLAN this phase well?

This document is grounded in the current repo contents under:
- `web-ui-spec-unpacked-20260327/scripts/` (existing deterministic analyzers/generators)
- `web-ui-spec-unpacked-20260327/commands/docapi.md` (current intended CLI-ish behavior, via command doc)
- `web-ui-spec-unpacked-20260327/configs/project_config.json` (project defaults)
- `web-ui-spec-unpacked-20260327/skills/web-ui-spec/samples/` (API config JSON shapes)

Phase 1 must satisfy: **PIPE-01**, **PIPE-02**, **PIPE-03**.

---

## Executive Findings (Plan Inputs)

1. **Endpoint discovery already exists in-script** via `extract_api_inventory.py`, but it is oriented around scanning *all* controllers under a backend Java root and outputting CSV/Markdown. It is very close to PIPE-01, but needs a CLI entry flow, scoping by user target (package/path), and a JSON output shape suitable for interactive selection.

2. **“Analysis” for a selected API already exists** via `analyze_code.py` and `gitnexus_adapter.py`. It can produce a single `analysis_result.json` containing:
   - discovered files (controllers/services/mappers/xml/vue)
   - extracted request/response param candidates with confidence
   - uncertainty notes
   This is directly usable for PIPE-02 if we wrap it behind the new CLI and write artifacts deterministically.

3. **Deterministic “analysis -> api_config.json” (API spec config) does NOT exist yet** as a dedicated script (unlike UI config, which has `build_ui_config_from_analysis.py`). We must plan (and implement in Phase 1) a new deterministic transformer to satisfy PIPE-03.

4. **API config JSON shape is already implicitly specified** by:
   - `commands/docapi.md` (the “hearing mode” JSON scaffold)
   - `skills/web-ui-spec/samples/api_sample_minimal.json` (minimal viable config)
   - `generate_api_spec.py` (consumes config and can merge defaults from `configs/project_config.json`)
   Phase 1 should generate this shape without any LLM, using deterministic rules and placeholders where needed.

5. **Validation utilities exist but are UI-centric**:
   - `scripts/config_schema.py` validates *UI* config JSON (fields like `cover.function_id`, `processing.apis`, etc.)
   - `scripts/validate_spec.py` validates *UI workbook* outputs
   There is no equivalent validator for API config JSON; Phase 1 planning should include a lightweight API-config validation pass (even if only structural checks) to keep artifacts reliable.

---

## Repository Reality Check (What’s Here Today)

### Existing Scripts That Matter For Phase 1

**API inventory / scan**
- `web-ui-spec-unpacked-20260327/scripts/extract_api_inventory.py`
  - Parses `*Controller.java` files under a backend root.
  - Extracts: category, Javadoc first-line description, API path (class + method mapping), HTTP method, and a usage/unused guess based on frontend literal URL evidence.
  - Limitations to plan around:
    - If mapping is not a literal string (constants/expressions), it can fall back to “判定不可” states.
    - It is built as a “generate inventory file” tool, not an interactive scan for a single target.

**Selected API analysis (controller/service/mapper/xml discovery + param candidates)**
- `web-ui-spec-unpacked-20260327/scripts/analyze_code.py`
  - Can start from `--feature`, `--url`, `--files`, or `--mapper`.
  - Produces `analysis_result.json` (default name) containing:
    - `discovered_files` buckets (controllers/services/mappers/mybatis_xml/vue/api_services)
    - `request_params` / `response_params` as candidate keys + source + confidence
    - `uncertain` list
    - `llm_context_files` (prioritized files to show an LLM, but Phase 1 can treat them as “evidence pointers” for auditability)
  - Has an `--engine heuristic|gitnexus|hybrid` switch.
  - For `gitnexus|hybrid`, it requires explicit `--front-root` and `--back-root` (good: keeps roots explicit; bad: more flags).

- `web-ui-spec-unpacked-20260327/scripts/gitnexus_adapter.py`
  - Wraps `gitnexus query` calls to narrow scope (front/back) and normalizes results into analyze_code-consumable JSON fields.
  - Planning implication:
    - Phase 1 should not *depend* on gitnexus being installed/configured, per deterministic/local-first goals.
    - But the CLI can optionally support a “hybrid scope” mode when gitnexus is available.

**API config consumer (not required in Phase 1, but defines the contract)**
- `web-ui-spec-unpacked-20260327/scripts/generate_api_spec.py`
  - Consumes `api_config.json` and produces an Excel API design workbook.
  - Merges `configs/project_config.json` defaults into `cover` (company/project/system/author/dates).
  - Planning implication:
    - Even if Phase 1 doesn’t produce Excel (PIPE-04 is Phase 2), this generator is the canonical “contract check” for `api_config.json`.
    - A Phase 1 “validate api_config.json by loading/normalizing” step is cheap insurance.

### Existing Docs / Samples That Define API Config Shape

**`commands/docapi.md`** defines a JSON structure after “hearing mode”:
- `cover`: `api_name`, `api_id`, dates, etc.
- `api_info`: `method`, `url`, `description`
- `request_params[]` and `response_params[]`: `item_name`, `required`, `data_type`, `data_length`, `description`, `example`, `depth`
- plus optional-ish: `overview`, `sequence`, `processing_detail`

**`skills/web-ui-spec/samples/api_sample_minimal.json`** confirms:
- Minimal viable output is: `cover`, `api_info`, `request_params`, `response_params`
- `overview` is optional but supported, and drives flowchart rendering if present.

---

## Phase 1 Deliverables (PIPE-01/02/03) As Artifact Contracts

Phase 1 success criteria and context require deterministic, auditable intermediate artifacts:
- `scan.json` (discovery output; list of API candidates)
- `analysis.json` (resolved context for one selected API; derived from `analyze_code.py` output)
- `api_config.json` (baseline deterministic config for `generate_api_spec.py`)
- `manifest.json` (run index with metadata and artifact paths)

### Recommended JSON Shapes (Plan-Level, Not Final)

#### `scan.json`
Purpose: deterministic output of “what was discovered and why it is selectable”.

Minimum fields worth standardizing in Phase 1:
- `tool`: name + version (even if version is “0.0.0-dev” initially)
- `inputs`: the user’s target (`--package` / `--path` / `--api`)
- `roots`: resolved backend root + optional frontend root
- `candidates[]`: each with:
  - `id`: stable ID used downstream (recommend `METHOD + " " + PATH`)
  - `method`, `path`
  - `summary`: javadoc first-line or inferred method name
  - `controller`: class and method name if known
  - `evidence`: file path(s), mapping annotation snippets if available
  - `confidence`: `HIGH|MEDIUM|LOW` (based on literal resolvability, duplicate ambiguity, etc.)
- `dedupe`: record the dedupe key used (`method+path`)
- `warnings[]`: e.g. constant-expression mappings, duplicates, missing descriptions

Implementation grounding:
- Use the extraction behavior from `extract_api_inventory.py` as the starting point.

#### `analysis.json`
Purpose: single selected API’s context plus extracted param candidates and uncertainties.

Recommendation:
- Keep the shape close to `analyze_code.py` output (to avoid rewriting the analyzer in Phase 1).
- Add a thin wrapper header:
  - `selected_api`: method/path and which candidate index was chosen
  - `generated_at`, `tool_version`
  - `evidence_roots` (front/back roots)

#### `api_config.json`
Purpose: baseline config that `generate_api_spec.py` can consume.

Minimum viable contract (grounded by `api_sample_minimal.json`):
- `cover.api_name`: can be derived from scan `summary` or fallback to `{method} {path}`
- `cover.api_id`: recommend using the API path (e.g. `api/aplAprList/show` style) or `method+path`-based stable key
- `api_info.method` and `api_info.url`: from scan result
- `api_info.description`: from scan summary / javadoc / method inference
- `request_params[]` and `response_params[]`:
  - Deterministically mapped from `analysis.json` candidates
  - Depth handling: Phase 1 can default to `depth: 0` unless reliable nesting evidence exists
  - `required`: default to `△` unless evidence indicates required (MyBatis `#{param}` or controller method signature hints may allow stronger claims)
  - `data_type`: default to `"String"` or `"Object"` when unknown; record uncertainty in `analysis.json` rather than polluting `api_config.json`

Optional-but-useful if deterministically derivable:
- `overview.summary` + `overview.flow_steps`:
  - Can be a rule-based skeleton: `開始 -> パラメーター検証 -> DBアクセス -> レスポンス返却 -> 終了`
- `sequence` and `processing_detail`:
  - Phase 1 context explicitly allows these to be “rule-based baseline drafts”
  - Plan should treat them as skeletons to be refined later (Phase 3+)

---

## Deterministic Transformation: `analysis.json` -> `api_config.json` (PIPE-03)

There is no dedicated script today. Planning needs to pin down:

### Inputs We Can Reliably Use (From `analyze_code.py`)
From observed output structure (via `analyze_code.py` code and existing `tmp_*.json` artifacts in repo root/unpacked):
- `request_params[]`: objects with at least `name`, `source`, `confidence`
- `response_params[]`: same
- `uncertain[]`: list of strings (already a great audit surface)
- `discovered_files.*`: gives paths to controllers/services/mappers/xml; useful for run manifest + traceability

### Suggested Deterministic Rules (Phase 1 Scope)
Rules must be stable across runs and not rely on LLM inference.

Proposed mapping:
- `cover.api_name`:
  - Use scan `summary` if present.
  - Else infer from URL tail: `show/search/update/delete` -> Japanese verb label map (similar to helper logic already used in `build_ui_config_from_analysis.py` for operation labels).
- `cover.api_id`:
  - Prefer a stable ID derived from URL path with leading `/api/` stripped (as shown in samples).
  - Include HTTP method only if needed to avoid collisions.
- `api_info.method` + `api_info.url`: direct from selected candidate.
- `request_params`:
  - For each `analysis.request_params[i]`:
    - `item_name`: `name`
    - `required`: `○` only if confidence is `HIGH` and source indicates DB binding (e.g., MyBatis `#{...}`); otherwise `△`
    - `data_type`: `"String"` default; `"Array"` if name ends with `List` and evidence is strong; otherwise `"Object"` for map-like fields
    - `data_length`: `"-"`
    - `description`: deterministic template: `"{item_name}（要確認）"` or `"パラメーター（{item_name}）"`
    - `example`: `""`
    - `depth`: `0`
- `response_params`: similar rules; prefer `"Array"` when name ends with `List`, else `"String"` default.

Key planning decision:
- Keep `api_config.json` “clean” for downstream generators (per Phase 1 context).
- Put evidence/confidence/conflicts into `analysis.json` (and/or a dedicated `evidence.json` if needed), not into `api_config.json`.

---

## CLI Entry Flow (PIPE-01 + Selection UX)

Phase context locks these decisions:
- Packaged Python tool with console entrypoint.
- Daily entry: `docapi generate`
- Keep subcommands: `scan`, `analyze`, `draft` (and later `export`).
- Interactive by default, but support non-interactive flags (`--pick`, `--yes`, `--non-interactive`).
- Inputs are explicit: `--api`, `--package`, `--path`.

Planning implications grounded in repo reality:
- The existing `/docapi` behavior in `commands/docapi.md` is a Claude plugin command spec, not a pip-installable CLI.
- Phase 1 will have to introduce an actual CLI package layer that wraps:
  - `extract_api_inventory.py` (scan)
  - `analyze_code.py` (analysis)
  - a new `build_api_config_from_analysis.py` (draft)

### Scoping a Backend “Package” Deterministically
User will likely provide one of:
- `--package jp.co.fminc.socia.aplAprList` (logical package)
- `--path .../src/main/java/jp/co/fminc/socia/aplAprList` (filesystem)

Planning approach:
- Resolve the backend java root (either explicit `--back-root` or inferred from `--path`).
- If `--package`:
  - Convert to relative path: `jp/co/fminc/socia/aplAprList`
  - Search controllers under that directory, not the entire repo.
- If `--path`:
  - If directory: scan `*Controller.java` under it.
  - If file: scan only that controller file.

This is strictly more targeted than `extract_api_inventory.py`’s default behavior and aligns with “point at a backend package”.

---

## Implementation Slices (How To Break Phase 1 Down)

These slices are chosen to minimize risk and maximize reuse:

1. **Slice A: Scan API candidates (PIPE-01)**
   - Implement `docapi scan --package/--path` to produce `scan.json`.
   - Reuse parsing logic from `extract_api_inventory.py`.
   - Add deterministic candidate IDs and dedupe by `method+path`.
   - Output should be stable across runs (sort order + stable IDs).

2. **Slice B: Interactive selection + run directory contract**
   - Implement selection UX:
     - If multiple candidates: numbered list + `1,3,5` parsing
     - Default single selection
   - Introduce run directory:
     - Name: `YYYYMMDD-HHMMSS_{sanitized-api-id}` (Phase 1 context requirement)
     - Always write `manifest.json` + `scan.json` copy + placeholders

3. **Slice C: Analyze selected API (PIPE-02)**
   - Wrap `analyze_code.py` execution (import as module or subprocess) to produce `analysis.json`.
   - Ensure “no manual locating”:
     - CLI should infer and pass roots consistently.
     - If front root is absent, proceed with backend-only evidence and record warnings.

4. **Slice D: Draft baseline `api_config.json` (PIPE-03)**
   - Implement deterministic transformer:
     - `analysis.json` + selected candidate -> `api_config.json`
     - Prefer minimal config contract first; add skeleton `overview/sequence/processing_detail` if feasible.
   - Record uncertainties and evidence references in `analysis.json` and `manifest.json`.

5. **Slice E: Validation pass (Phase 1 quality bar)**
   - Add a lightweight structural validator for `api_config.json`:
     - Ensure required keys exist: `cover.api_name`, `cover.api_id`, `api_info.method`, `api_info.url`, arrays exist
   - Optionally run `generate_api_spec.py` in a “load-only” mode (if feasible) or as a separate opt-in check.

---

## Risks and Edge Cases (Plan Must Address)

### Discovery / Scan Risks
- **Spring mapping expressions**:
  - Non-literal mapping values (constants, concatenation) will reduce confidence.
  - Multi-path arrays (`{"/a", "/b"}`) need expansion into multiple candidates.
- **Class-level + method-level mapping composition**:
  - Normalization must avoid double slashes and preserve path variables.
- **Duplicate endpoints**:
  - Must dedupe by `method+path` and keep evidence of collisions.

### Analysis Risks (Selected API)
- **Front-end wrapper functions**:
  - `analyze_code.py` includes patterns for `querypost/queryget/...` and URL variable concatenation.
  - Still, some projects may encode base URLs in complex ways; plan should preserve “unresolved URL expression” as uncertainty rather than silently skipping.
- **MyBatis evidence quality**:
  - `#{...}` params are “high trust” but only found if XMLs are discovered correctly.
- **Server-injected parameters**:
  - `code2excel-protocol.md` stresses server-injected params (RedisUtil/baseDate/kaisyaCd) must be represented clearly.
  - Phase 1 should at least preserve this as `uncertain` evidence (or a reserved section in analysis) even if it cannot deterministically identify all injected params yet.

### Drafting Risks (`api_config.json`)
- **Type/requiredness is often unknowable deterministically** in Map-based projects.
  - Phase 1 should be conservative: default to optional and generic types, but keep evidence in `analysis.json`.
- **Nested response structures**:
  - Without strong evidence, depth must default to 0 to avoid fabricating structure.
  - Plan should define when `depth: 1` is allowed (e.g., detected `List<Map<...>>` patterns or Vue `res.data.list[i].field` evidence).

---

## Testing Strategy (Plan Must Be Specific)

Phase 1 needs tests that cover determinism and artifact shapes more than semantic correctness.

Recommended layers:

1. **Unit tests for scan parsing**
   - Fixture `Controller.java` samples:
     - simple literal `@RequestMapping("/api/x") + @PostMapping("/show")`
     - non-literal mapping (constant) to ensure confidence drops and warnings appear
     - multiple mappings per method
   - Assert `scan.json` candidate count, stable sort, dedupe rules.

2. **Golden-file tests for `analysis -> api_config`**
   - Provide a minimal `analysis.json` fixture with known request/response candidates.
   - Assert output `api_config.json` matches expected stable JSON (ordering, defaults).

3. **CLI integration smoke test**
   - Run `docapi generate --path <fixture>` in non-interactive mode (`--pick 1 --yes`).
   - Assert run directory exists and contains: `manifest.json`, `scan.json`, `analysis.json`, `api_config.json`.

4. **Optional contract test against generator**
   - Load `api_config.json` into `generate_api_spec.py` without writing Excel (if not possible, skip in Phase 1; keep for Phase 2).

---

## Validation Architecture

This repo already shows a pattern for validation as a first-class stage:

### Existing Validators
- `web-ui-spec-unpacked-20260327/scripts/config_schema.py`
  - Validates UI config JSON for the UI generator (`generate_from_template.py`).
  - Returns errors + warnings.

- `web-ui-spec-unpacked-20260327/scripts/validate_spec.py`
  - Validates UI workbook (`.xlsx`) outputs for sheet structure, header formulas, object completeness, cross references, etc.
  - Emits a JSON report with a pass/fail + severity counts.

### What Phase 1 Should Add (Plan-Level)
To make Phase 1 artifacts safe to consume later, mirror the same “validate early” posture for API artifacts:

- **API config structural validation** (new, Phase 1):
  - Check required keys exist and types are correct.
  - Check that `api_info.method` is one of `GET|POST|PUT|DELETE|PATCH`.
  - Check `request_params[]/response_params[]` items have required fields with sane defaults.

- **Run manifest validation** (new, Phase 1):
  - Ensure artifact paths listed in `manifest.json` exist.
  - Ensure run directory is self-contained and reproducible.

Rationale:
- Later phases (export/review/repair) should not have to rediscover “missing basics”.
- Structural validation is cheap and deterministic, and aligns with the local-first auditability constraint.

---

## Planning Checklist (Concrete Decisions To Make In 01-PLAN)

1. Define the exact `scan.json` / `analysis.json` / `api_config.json` / `manifest.json` schemas (minimum required fields + ordering rules).
2. Decide whether Phase 1 CLI wraps scripts via import (preferred for speed) or subprocess (preferred for isolation).
3. Decide the required CLI flags for roots:
   - `--back-root` mandatory? or infer from `--path`?
   - `--front-root` optional?
4. Define deterministic selection rules and non-interactive operation contract (`--pick`, multi-select parsing).
5. Choose a minimal API config drafting rule set that is conservative and auditable.
6. Add validation commands or implicit validation steps as part of `docapi generate`.

---

## Sources Consulted (Repo Files)

- `.planning/phases/01-api-scan-entry/01-CONTEXT.md`
- `.planning/REQUIREMENTS.md` (PIPE-01/02/03)
- `web-ui-spec-unpacked-20260327/commands/docapi.md`
- `web-ui-spec-unpacked-20260327/configs/project_config.json`
- `web-ui-spec-unpacked-20260327/scripts/extract_api_inventory.py`
- `web-ui-spec-unpacked-20260327/scripts/analyze_code.py`
- `web-ui-spec-unpacked-20260327/scripts/gitnexus_adapter.py`
- `web-ui-spec-unpacked-20260327/scripts/generate_api_spec.py`
- `web-ui-spec-unpacked-20260327/scripts/config_schema.py`
- `web-ui-spec-unpacked-20260327/scripts/validate_spec.py`
- `web-ui-spec-unpacked-20260327/skills/web-ui-spec/samples/api_sample_minimal.json`
- `web-ui-spec-unpacked-20260327/skills/web-ui-spec/samples/comprehensive_sample.json` (for config conventions; primarily UI, but establishes drafting/quality patterns)

