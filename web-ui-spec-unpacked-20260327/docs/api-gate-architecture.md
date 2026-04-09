# API Gate Architecture

## Goal

Keep workbook generation deterministic while adding AI-assisted gate review as an optional, independent judge layer.

## Roles

- `Generator`: deterministic scripts that produce `analysis.json`, `api_config.json`, and `api_spec.xlsx`
- `Approval Trust Judge`: checks whether a draft is evidence-backed before export
- `Approval Quality Judge`: checks whether a draft is written well before export
- `Postcheck Trust Judge`: checks whether the generated workbook still matches the approved contract
- `Postcheck Quality Judge`: checks whether the generated workbook is readable and template-faithful
- `Gate Arbiter`: aggregates judge results into `pass|review|fail`
- `Repair`: consumes structured findings and applies deterministic config-side fixes only

## Current Phase-1 Behavior

- Deterministic reports remain the source of truth.
- Provider-backed judge calls are advisory only.
- AI findings are recorded independently per judge stage.
- No AI stage writes directly into the workbook.
- Supported phase-1 judge backends are:
  - `ollama` for local models
  - `openai` for OpenAI-hosted Codex/OpenAI models such as `gpt-5-codex`
- For `openai`, provider settings can be derived from `~/.codex/config.toml` and credentials can fall back to `~/.codex/auth.json`, so the judge path can reuse the user's existing Codex setup without a separate Ollama stack.

## Artifacts

### Approval

- `approval_trust.json`
- `approval_quality.json`
- `approval_gate.json`

### Postcheck

- `postcheck_snapshot.json`
- `postcheck_trust.json`
- `postcheck_quality.json`
- `postcheck_gate.json`

### Optional LLM Audit

- `llm/prompts/approval_trust_judge.md`
- `llm/prompts/approval_quality_judge.md`
- `llm/prompts/postcheck_trust_judge.md`
- `llm/prompts/postcheck_quality_judge.md`
- matching `responses/` and `decisions/`
- `manifest.json` provider metadata now records config origin and auth origin for auditability

## Why This Shape

- Trust and quality are deliberately separated to avoid one judge diluting the other.
- Approval and postcheck are separate because draft correctness and final workbook correctness are not the same problem.
- Shared skill/rubric files keep the gate standard single-sourced.
