# Feedback Loop

Use this reference when a user reports a problem in a generated workbook and the goal is to strengthen the system instead of applying only a one-off fix.

## Goal

Turn each user comment into four possible outputs:

- current run repair
- writer rule candidate
- gate rule candidate
- regression candidate

## Feedback Record Contract

Each feedback record should capture:

- `feedback_id`
- `created_at`
- `run_dir`
- `artifact`
- `sheet`
- `cell`
- `issue_type`
- `severity`
- `scope`
- `actual`
- `expected`
- `comment`
- `evidence_source`
- `run_context`

## Issue Type Guidelines

Recommended `issue_type` values:

- `layout`
- `mapping`
- `hierarchy`
- `naming`
- `sequence`
- `processing_detail`
- `evidence_mismatch`
- `missing_content`
- `extra_content`

## Classification Intent

The classifier should answer:

1. Is this mainly a Writer problem?
2. Is this also a Gate miss?
3. Does this deserve a regression?
4. Is this only a one-off repair?

## Promotion Rules

- Promote to `writer_rule_candidate` when the problem can be generated correctly by deterministic logic next time.
- Promote to `gate_rule_candidate` when the generated output was wrong but the current validation/gate flow did not block it strongly enough.
- Promote to `regression_candidate` when the issue is repeatable, important, and stable enough to encode as a test or fixture assertion.
- Keep as `point_fix_only` when it is clearly a user-specific preference or a one-off presentation choice.

## Gate Miss Heuristic

Treat the feedback as a likely gate miss when:

- the issue affects correctness or delivery quality, and
- `workbook_validation`, `postcheck_gate`, and `review_status` did not already surface the problem clearly enough

## Recommended Follow-up

- `writer` only:
  update generator/builder/glossary logic
- `gate` only:
  tighten validation or postcheck rules
- `writer + gate`:
  do both, then add regression coverage
- `point_fix_only`:
  repair the current run without broadening the rule set
