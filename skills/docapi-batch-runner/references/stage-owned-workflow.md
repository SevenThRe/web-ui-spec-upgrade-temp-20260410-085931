# Stage-Owned Workflow

Use this reference with `scripts/batch_stage_workflow.py`.

## Purpose

Turn control-plane stage status into owner queues and handoff artifacts.

This layer does not execute work. It tells operators:

- which stage is currently actionable for each target
- which owner should take that work
- which artifacts the owner needs

## Inputs

- `batch-control-plane.json`
- optional owner assignment overrides

## Output

- `batch-stage-workflow.json`

## Recommended owner defaults

- `scan` → `inventory_scope`
- `analysis` → `inventory_scope`
- `draft` → `writer`
- `export` → `writer`
- `workbook_validation` → `quality_gate`
- `approval_gate` → `trust_gate`
- `postcheck_gate` → `quality_gate`
- `review` → `reviewer`
- `repair` → `repairer`

## Recommended target fields

- `current_stage`
- `current_owner`
- `next_stage`
- `next_owner`
- `handoff_artifacts`
- `overall_status`

## Queue behavior

- Targets with no run artifacts yet should generally queue to `scan`.
- Targets with gate or validation `review`/`failed` signals should queue to `review`.
- Targets with review findings should queue to `repair`.
- Passed targets should not appear in actionable queues.
