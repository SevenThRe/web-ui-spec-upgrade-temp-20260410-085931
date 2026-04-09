---
name: api-spec-gate-trust
description: Judge whether an API spec draft or generated workbook is trustworthy and evidence-backed. Use when running approval or postcheck gates for API design documents, checking whether parameter hierarchy, required flags, API IDs, sequence contracts, DB/table references, and workbook cells remain faithful to source code evidence and deterministic config artifacts.
---

# API Spec Gate Trust

Use this skill to judge trustworthiness only. Focus on whether the document can be believed, not whether it reads elegantly.

## Workflow

1. Read `references/constitution.md`.
2. Read `references/trust-rubric.md`.
3. Determine the stage:
   - `approval`: inspect `analysis.json`, `api_config.json`, `quality_report.json`, glossary evidence, and source references.
   - `postcheck`: inspect the generated workbook, workbook snapshot, `workbook_validation.json`, and compare against `api_config.json`.
4. Emit structured findings only. Do not rewrite the workbook.

## Hard Rules

- Treat evidence mismatch as more severe than wording problems.
- Fail when required data is missing, mismatched, or silently flattened.
- Prefer explicit evidence references over inference.
- Mark a finding `repairable=false` unless a deterministic config rewrite can fix it.
- Ignore pure style preferences unless they affect correctness.

## Output Contract

Return JSON with:
- `status`: `pass|review|fail`
- `blocking`: boolean
- `summary`: short text or object
- `findings`: array of objects with `severity`, `code`, `message`, `path`, `repairable`

## References

- Read [constitution](references/constitution.md) first.
- Read [trust-rubric](references/trust-rubric.md) for stage-specific blocking rules.
