---
name: web-ui-spec-harness
description: Harness-style operating skill for the web-ui-spec-upgrade repository. Use when Codex needs to start or continue work in this repo, run initialization or verification, choose the correct work lane for UI spec generation, API spec promotion, validation, or harness maintenance, and coordinate the existing web-ui-spec skill with the repo state files.
---

# Web UI Spec Harness

Use this skill as the repo operating layer. Keep detailed spreadsheet-writing rules inside `../../web-ui-spec/`.

## Start Here

1. Read `../../AGENTS.md`
2. Run `powershell -File ../../scripts/init-harness.ps1`
3. Read `../../harness/progress.md`
4. Read `../../harness/feature-list.json`
5. Read the domain material that matches the task:
   - `../../web-ui-spec/SKILL.md` for UI design-spec work
   - `references/repo-workflow.md` for repo workflow and verification policy
   - `references/project-opportunities.md` when deciding what skill or harness addition to build next

## Work Lanes

- `ui-spec`: primary path, use `../../web-ui-spec/` scripts and references
- `validation`: validate or review generated workbooks with `../../web-ui-spec/scripts/validate_spec.py`
- `api-spec`: inspect `../../web-ui-spec-unpacked-20260327/` as reference and promote carefully
- `harness`: update startup rules, state files, and this skill

## Rules

- Prefer scripts over direct `.xlsx` edits whenever possible.
- Keep generated artifacts outside tracked source unless the user explicitly wants them committed.
- Treat `../../web-ui-spec-unpacked-20260327/` as a snapshot, not the default source of truth.
- Before finishing, record what was verified in `../../harness/progress.md`.

## Useful Commands

```powershell
powershell -File scripts/init-harness.ps1
python web-ui-spec/scripts/generate_from_template.py web-ui-spec/samples/sample_config.json -o tmp_harness_smoke.xlsx
python web-ui-spec/scripts/validate_spec.py tmp_harness_smoke.xlsx
```

Use the smoke generation command only when generation, template, or validation behavior changed.
