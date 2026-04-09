# Project Opportunities

Harness thinking suggests the next high-value skills for this repo are not generic. They should wrap the existing scripts into reliable operating paths.

## Best Next Skills

### 1. `docui-scope-builder`

Purpose:
Turn a user-provided feature name, file path, or API URL into a scoped JSON config for UI-spec generation.

Why it helps:
- Reduces manual config authoring
- Makes `analyze_code.py` the real entrypoint instead of an optional helper
- Fits the existing code-first workflow described in the snapshot `docui` command

### 2. `docapi-batch-runner`

Purpose:
Promote the API-spec batch workflow from `web-ui-spec-unpacked-20260327/commands/docapi.md` into a first-class skill.

Why it helps:
- The repo already has useful API-spec assets in the snapshot
- Batch generation is repetitive and benefits from a deterministic skill wrapper
- It provides a clearer upgrade path than manually editing unpacked files

### 3. `spec-quality-gate`

Purpose:
Run workbook validation, summarize blocking issues, and classify warnings versus required fixes.

Why it helps:
- Validation is already implemented but not packaged as a dedicated review skill
- Review-only tasks should not load the full generation workflow
- This creates a clean "done or not done" gate for generated specs

### 4. `spec-diff-review`

Purpose:
Compare generated `.xlsx` plus source JSON against prior reference specs and highlight missing objects, API mappings, or wording drift.

Why it helps:
- This repo contains many reference spreadsheets
- Drift detection is manual today
- It is a strong harness addition for regression prevention

## Recommendation Order

1. Build `docapi-batch-runner` if API work is the next priority
2. Build `spec-quality-gate` if review throughput is the bigger pain
3. Build `docui-scope-builder` when UI-spec generation needs less manual setup
