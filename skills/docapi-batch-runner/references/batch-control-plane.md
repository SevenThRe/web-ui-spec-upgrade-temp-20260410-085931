# Batch Control Plane

Use this reference with `scripts/batch_control_plane.py`.

## Purpose

Turn a batch plan, execution state, and run-local artifacts into one durable shared status view.

The control plane does not replace:

- `batch-plan.json`
- `batch-execution-state.json`
- run-local `manifest.json`

It derives from them so operators can inspect a batch without manually opening every run directory.

## Inputs

- `batch-plan.json`
- `batch-execution-state.json` (optional but strongly recommended)
- output root containing run directories and published workbooks

## Core behavior

- One `batch-control-plane.json` tracks per-target stage status.
- Targets remain keyed to the planner index so the view can survive partial execution.
- Run-local artifacts remain the source of truth for gate and repair stages.
- Missing artifacts should produce explicit stage states such as `missing` or `not_started`, not silent omission.

## Recommended top-level fields

- `schema_version`
- `generated_at`
- `plan_path`
- `execution_state_path`
- `output_root`
- `batch_status`
- `targets`
- `counts`

## Target fields

- `index`
- `mode`
- `value`
- `label`
- `run_dir`
- `api_id`
- `api_path`
- `published_output_path`
- `overall_status`
- `stages`

## Recommended stages

- `scan`
- `analysis`
- `draft`
- `export`
- `planning`
- `execution`
- `workbook_validation`
- `approval_gate`
- `postcheck_gate`
- `review`
- `repair`
- `summary_ready`

## Status values

Use explicit machine-readable values such as:

- `not_started`
- `ready`
- `running`
- `passed`
- `review`
- `failed`
- `missing`
- `completed`

The control plane may also attach evidence fields for each stage, such as report paths, counts, or pipeline metadata.

## Operator expectations

- Operators should be able to see which targets are blocked at which stage.
- Operators should be able to identify a run directory and published workbook path from the same record.
- The control plane should tolerate partially completed batches where some targets have no run directory yet.
