# Batch Execution State

Use this reference with `scripts/execute_docapi_batch.py`.

## Purpose

Persist batch execution progress so a planned docapi batch can be inspected or resumed safely.

## Core behavior

- One state file tracks the entire batch.
- Waves execute in numeric order.
- Targets transition through machine-readable statuses.
- Console output is not the source of truth.

## Recommended state fields

- `schema_version`
- `plan_path`
- `execution_root`
- `status`
- `started_at`
- `completed_at`
- `updated_at`
- `current_wave`
- `defaults`
- `waves`

Each wave should record:

- `wave`
- `serial`
- `status`
- `started_at`
- `completed_at`
- `targets`

Each target should record:

- `index`
- `mode`
- `value`
- `label`
- `command`
- `status`
- `started_at`
- `completed_at`
- `exit_code`
- `run_dir`
- `outcome`
- `stdout_path`
- `stderr_path`

## Target status values

- `planned`
- `running`
- `passed`
- `review`
- `failed`
- `skipped`

## Wave status values

- `planned`
- `running`
- `passed`
- `review`
- `failed`
- `skipped`

## Resume behavior

- Terminal target statuses are reused on resume.
- A target left in `running` from a previous interrupted attempt should be reset to `planned` before re-execution.
- The executor should not reconstruct state from shell history; it should rely on the saved JSON.

## Summary integration

`summarize_docapi_batch.py` may merge execution state into run summaries. The state contract should therefore remain stable and machine-readable.
