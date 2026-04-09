---
name: api-spec-gate-quality
description: Judge whether an API spec draft or generated workbook is written and formatted well. Use when running approval or postcheck gates for API design documents, especially to review Japanese item naming, sheet layout fidelity, hierarchy display, indentation, style continuation, processing-detail readability, and overall workbook presentation quality.
---

# API Spec Gate Quality

Use this skill to judge writing and presentation quality only. Do not re-evaluate source-code truth unless quality visibly damages comprehension.

## Workflow

1. Read `references/constitution.md`.
2. Read `references/quality-rubric.md`.
3. Determine the stage:
   - `approval`: judge whether the draft is specific, readable, and template-aligned before export.
   - `postcheck`: judge whether the generated workbook looks and reads like a deliverable spec, not a raw dump.
4. Emit structured findings only. Do not rewrite the workbook.

## Hard Rules

- Penalize generic wording and template leftovers.
- Penalize hierarchy loss even when the raw values still exist.
- Penalize style breaks that make the workbook visibly inconsistent.
- Keep trust and quality separate: a beautiful lie still fails elsewhere.

## Output Contract

Return JSON with:
- `status`: `pass|review|fail`
- `blocking`: boolean
- `summary`: short text or object
- `findings`: array of objects with `severity`, `code`, `message`, `path`, `repairable`

## References

- Read [constitution](references/constitution.md) first.
- Read [quality-rubric](references/quality-rubric.md) for stage-specific scoring guidance.
