# AGENTS.md

This repository packages tooling and skills for generating and validating Japanese Excel-based UI and API design specs.

## Startup Workflow

Before writing code:

1. Run `powershell -File scripts/init-harness.ps1`
2. Read `harness/progress.md`
3. Read `harness/feature-list.json`
4. Choose one work lane: `ui-spec`, `api-spec`, `validation`, or `harness`
5. Read `web-ui-spec/SKILL.md` for domain work, or `skills/web-ui-spec-harness/SKILL.md` for repo operations

## Working Rules

- Keep scope to one work lane at a time.
- Treat `web-ui-spec-unpacked-20260327/` as a reference snapshot unless the user explicitly asks to promote or modify it.
- Prefer scripted generation and validation over manual `.xlsx` edits.
- Keep generated artifacts out of tracked source unless the user explicitly wants them committed.
- If code, samples, and spreadsheets disagree, prefer code and checked-in config over spreadsheet guesswork.
- Record verification evidence before claiming work is finished.

## Canonical Paths

- `web-ui-spec/`: primary UI-spec skill and generation scripts
- `skills/web-ui-spec-harness/`: harness skill for operating this repo
- `harness/feature-list.json`: current work lanes and readiness
- `harness/progress.md`: latest verified work log
- `harness/session-handoff.md`: restart notes for the next session

## Verification Commands

- `python -m py_compile web-ui-spec/scripts/analyze_code.py web-ui-spec/scripts/generate_from_template.py web-ui-spec/scripts/validate_spec.py`
- `python web-ui-spec/scripts/generate_from_template.py web-ui-spec/samples/sample_config.json -o tmp_harness_smoke.xlsx`
- `python web-ui-spec/scripts/validate_spec.py tmp_harness_smoke.xlsx`

Run the smoke generation only when the task touches generation, templates, or validation behavior.

## End of Session

Before ending:

1. Update `harness/progress.md`
2. Update `harness/session-handoff.md` if anything remains open
3. List the commands actually run as verification evidence
4. Leave the repository in a restartable state
