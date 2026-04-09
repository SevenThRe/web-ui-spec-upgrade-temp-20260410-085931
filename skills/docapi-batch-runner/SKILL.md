---
name: docapi-batch-runner
description: Batch-plan and execute multiple docapi API-spec runs in the web-ui-spec-upgrade repository. Use when Codex needs to process a directory of API config JSON files, run the repo-root `docapi` pipeline for multiple API URLs or packages, summarize many run directories under `output/`, or coordinate wave-based generate/review/repair work instead of one-off single API runs.
---

# Docapi Batch Runner

Use this skill as the repo-local operating layer for multi-API docapi work. Use the repo-root `scripts/docapi.py` surface as the default execution entrypoint, and use this skill to make batch work repeatable, reviewable, and restartable. The snapshot runtime stays underneath that wrapper until deeper promotion parity is proven.

## Start Here

1. Read `../../AGENTS.md`.
2. Run `powershell -File ../../scripts/init-harness.ps1`.
3. Read `../../harness/progress.md`.
4. Read `../../harness/feature-list.json`.
5. Stay in one lane:
   - `api-spec` for batch generate / gate / repair runs
   - `harness` only if you are updating this skill or its helper script

## Execution Root

Use these paths consistently:

- Repo root: `../../`
- Primary CLI wrapper: `../../scripts/docapi.py`
- Snapshot root: `../../web-ui-spec-unpacked-20260327/`
- Snapshot CLI implementation: `../../web-ui-spec-unpacked-20260327/scripts/docapi_cli.py`
- Config-dir scanner: `../../web-ui-spec-unpacked-20260327/scripts/batch_api_spec.py`
- Batch planner: `scripts/plan_docapi_batch.py`
- Batch executor: `scripts/execute_docapi_batch.py`
- Batch control plane: `scripts/batch_control_plane.py`
- Multi-pattern workbook validation: `scripts/validate_workbook_patterns.py`
- Glossary enrichment: `scripts/enrich_project_glossary.py`
- Feedback ingester: `scripts\ingest_docapi_feedback.py`
- Feedback classifier: `scripts\classify_docapi_feedback.py`
- Batch summary helper: `scripts/summarize_docapi_batch.py`

Run `docapi` commands from repo root using `../../scripts/docapi.py`. Only drop down into `../../web-ui-spec-unpacked-20260327/` when you are debugging or changing the snapshot implementation itself.

## Supported Batch Modes

### 1. API list batch

Use when the user gives multiple API URLs, packages, or file targets and wants the current promoted repo-root pipeline.

For each target, prepare a `generate` command using shared roots and output directory:

```powershell
python scripts/docapi.py generate --api <api-path> --back-root <back-root> --front-root <front-root> --yes --non-interactive --quality-gate off --ai-gate report --output-dir <repo-output-dir>
```

Prefer wave-based execution:

- Up to 3 concurrent runs when each task writes to its own run directory
- Serial execution when debugging a fragile family such as `gaibuDataTorikomi*`

### 2. Config directory batch

Use when the input is a directory of existing API config JSON files and the goal is inventory plus workbook generation.

First inventory the directory:

```powershell
python scripts/batch_api_spec.py scan <config-dir> --output-dir <repo-output-dir>
```

This yields a deterministic task list with `config_path`, `output_path`, `api_name`, and `api_id`.

### 3. Run summary / triage

Use when many run directories already exist under `output/` and the next task is to decide which runs passed, which need review, and which need repair.

Run:

```powershell
python ..\skills\docapi-batch-runner\scripts\summarize_docapi_batch.py ..\output --output-json ..\output\batch-summary.json
```

Read `references/batch-summary.md` before interpreting the result fields.

### 3.5 Execute a planned batch

Use when a `batch-plan.json` already exists and the next step is to run wave-ordered `docapi generate` commands with resumable state persistence.

```powershell
python ..\skills\docapi-batch-runner\scripts\execute_docapi_batch.py ..\output\batch-plan.json --resume
```

The executor:

- reads the planner output
- runs waves in order from the repo root
- persists batch state after each target transition
- records stdout/stderr log files per target
- captures detected run directories and terminal outcomes

Read `references/batch-execution-state.md` before changing the state contract.

### 3.6 Refresh the batch control plane

Use when operators need one shared, stage-by-stage status view for all targets in a batch.

```powershell
python ..\skills\docapi-batch-runner\scripts\batch_control_plane.py ..\output\batch-plan.json --execution-state ..\output\batch-execution-state.json --format text
```

The control plane:

- derives a `batch-control-plane.json` from the planner, executor state, and run-local artifacts
- shows per-target stage statuses such as execution, workbook validation, approval gate, postcheck gate, review, and repair
- keeps the planner index and run directory mapping stable for later owner assignment and triage

Read `references/batch-control-plane.md` before changing the control-plane schema.

### 3.7 Route stage-owned workflow

Use when the control plane already exists and operators need to know which owner should take the next actionable stage.

```powershell
python ..\skills\docapi-batch-runner\scripts\batch_stage_workflow.py ..\output\batch-control-plane.json --format text
```

The stage-owned workflow:

- maps actionable stages to explicit owners such as inventory, writer, reviewer, and repairer
- preserves run directory and report lineage as handoff artifacts
- produces `batch-stage-workflow.json` for queue-style coordination

Read `references/stage-owned-workflow.md` before changing the owner-routing schema.

### 3.8 Multi-pattern workbook validation

Use when the baseline workbook validator is not enough and operators need to compare one workbook against several expectation sets.

```powershell
python ..\skills\docapi-batch-runner\scripts\validate_workbook_patterns.py --run-dir ..\output\<run-dir> --format text
```

You can also add custom profile JSON files:

```powershell
python ..\skills\docapi-batch-runner\scripts\validate_workbook_patterns.py --run-dir ..\output\<run-dir> --patterns-json ..\output\family-patterns.json --format text
```

The validator:

- preserves gate-compatible top-level `status` and `issues`
- adds per-pattern diagnostics under `pattern_results`
- distinguishes hard failures from review-level pattern mismatches

Read `references/multi-pattern-validation.md` before changing the pattern schema.

### 3.9 Glossary enrichment

Use when Writer and Gate work need one richer terminology artifact that merges code-derived glossary data with curated docs or accepted workbook wording.

```powershell
python ..\skills\docapi-batch-runner\scripts\enrich_project_glossary.py --run-dir ..\output\<run-dir> --doc ..\output\terms.md --format text
```

The enricher:

- preserves the existing `tables`, `columns`, `fields`, and `lookup` shape
- merges source lineage and aliases instead of silently overwriting labels
- lets workbook-derived terminology reinforce future Writer and Gate behavior

Read `references/glossary-enrichment.md` before changing the merge rules.

### 4. Feedback learning loop

Use when a user reviews a generated workbook and points out a problem in a sheet, cell, section, naming rule, or evidence mapping.

First ingest the feedback into a normalized record:

```powershell
python ..\skills\docapi-batch-runner\scripts\ingest_docapi_feedback.py --run-dir ..\output\<run-dir> --sheet "APIシーケンス&DFD" --cell C10 --issue-type naming --severity medium --actual "..." --expected "..." --comment "user correction"
```

Then classify the record:

```powershell
python ..\skills\docapi-batch-runner\scripts\classify_docapi_feedback.py feedback\records\<feedback-id>.json
```

Read `references/feedback-loop.md` before deciding whether the output should strengthen Writer rules, Gate rules, Regression coverage, or only the current run repair path.

## Workflow

### Step 1. Normalize the batch request

Capture:

- target type: `api-list` or `config-dir`
- shared roots: `--back-root`, `--front-root`
- output root
- gate mode: default to `--ai-gate report`
- whether review/repair follow-up is in scope

If the user only says "batch this", infer the smallest stable batch and say what you inferred.

### Step 2. Build the task list

For API lists, prefer the planner script:

```powershell
python ..\skills\docapi-batch-runner\scripts\plan_docapi_batch.py --target "api:/api/example/show" --target "package:jp.co.fminc.socia.aplAprList" --back-root <back-root> --front-root <front-root> --output-dir ..\output --output-json ..\output\batch-plan.json
```

Read `references/target-list-format.md` first when the input comes from a file.

If you are not using the planner script, write a compact table in the response or notes with:

- target
- command mode (`--api`, `--package`, or `--path`)
- expected output root

For config directories, use `batch_api_spec.py scan` and keep the JSON output as the source of truth.

### Step 3. Execute in waves

Rules:

- Keep each task output isolated in the shared output root.
- Do not mix unrelated repo changes while a batch is running.
- If one task fails due to source-specific quality issues, continue the rest unless the user asked for all-or-nothing behavior.
- Prefer `generate` first. Run `review` or `repair` only on the subset that actually needs it.

### Step 4. Summarize and triage

Use `scripts/summarize_docapi_batch.py` on the output root.

When the operator first needs an at-a-glance stage matrix, refresh `scripts/batch_control_plane.py` before deciding which subset needs review or repair.

Interpretation:

- `pass`: workbook validation and gate status look clean enough for normal follow-up
- `review`: a human or follow-up repair pass is needed
- `fail`: generation or validation broke materially

Then act on the subset:

- `review` without repair artifacts: run `python scripts/docapi.py review --run-dir <run-dir>`
- `review` with deterministic config issues: run `python scripts/docapi.py repair --run-dir <run-dir>`
- `fail`: inspect the run-local `manifest.json`, `analysis.json`, and error output before retrying

## Hard Rules

- Treat `../../scripts/docapi.py` as the default promoted execution surface for operators.
- Treat `../../web-ui-spec-unpacked-20260327/` as a reference runtime and implementation root, not the operator-facing execution root.
- Do not claim batch success from `.xlsx` existence alone; inspect `manifest.json`, `workbook_validation.json`, and gate statuses.
- Default to `--ai-gate report`; use `strict` only when the user explicitly wants blocking behavior.
- Record verification evidence in `../../harness/progress.md` before finishing.
- Update `../../harness/session-handoff.md` when the new skill changes the recommended next move.

## References

- Read [ai-team-role-contracts](references/ai-team-role-contracts.md) when coordinating batch roles or explaining ownership boundaries.
- Read [batch-control-plane](references/batch-control-plane.md) when implementing or consuming shared batch-stage status.
- Read [stage-owned-workflow](references/stage-owned-workflow.md) when coordinating owner queues and handoff artifacts.
- Read [multi-pattern-validation](references/multi-pattern-validation.md) when validating workbooks against multiple expectation profiles.
- Read [glossary-enrichment](references/glossary-enrichment.md) when merging base glossary output with docs and workbook terminology.
- Read [batch-execution-state](references/batch-execution-state.md) when implementing or consuming executor state.
- Read [feedback-loop](references/feedback-loop.md) when turning user comments into durable writer/gate improvements.
- Read [target-list-format](references/target-list-format.md) when preparing planner inputs.
- Read [batch-summary](references/batch-summary.md) for summary semantics and triage rules.
