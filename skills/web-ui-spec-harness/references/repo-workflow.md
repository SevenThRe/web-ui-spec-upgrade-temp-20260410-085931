# Repo Workflow

## Startup Contract

Always start with:

1. `powershell -File scripts/init-harness.ps1`
2. `harness/progress.md`
3. `harness/feature-list.json`

This keeps session continuity outside chat history.

## Lane Selection

Pick one lane before touching files:

- `ui-spec`: edit `web-ui-spec/` and use its scripts
- `validation`: run validation and summarize blocking issues
- `api-spec`: inspect or promote files from `web-ui-spec-unpacked-20260327/`
- `harness`: update startup, state, or skill packaging

Do not mix lane changes unless the task explicitly requires it.

## Verification Matrix

| Change Type | Minimum Verification |
|---|---|
| Harness docs or state files | `powershell -File scripts/init-harness.ps1` |
| Python script changes in `web-ui-spec/` | `python -m py_compile ...` on changed scripts |
| Template or generation changes | smoke generation + workbook validation |
| Snapshot promotion work | run the promoted command path or explain why it is still reference-only |

## Snapshot Policy

`web-ui-spec-unpacked-20260327/` contains useful reference material, especially for API-spec generation. It is not the default package to extend. Promote files from it only when:

- the current task actually needs the capability
- the promoted subset is explicit
- the promoted flow is re-verified in the primary package
