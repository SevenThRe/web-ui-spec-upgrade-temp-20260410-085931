# Batch Summary

Use this reference when interpreting the output of `scripts/summarize_docapi_batch.py`.

## Purpose

The helper script scans an `output/` directory full of docapi run folders and emits a compact status view for each run plus aggregate counts. It is intended for batch triage, not for deep debugging.

## Inputs

- `output_root`: directory that contains one or more docapi run directories
- `--output-json`: optional path to persist the machine-readable summary

Each run directory is expected to contain at least `manifest.json`. Optional follow-up files include:

- `export.json`
- `review_findings.json`
- `repair_report.json`

## Per-run fields

- `run_dir`: absolute path to the run directory
- `api_id`: selected API identifier from the manifest
- `api_path`: HTTP path when available
- `started_at`, `completed_at`
- `engine`
- `provider`
- `published_output_path`: published workbook path when export exists
- `approval_gate`
- `postcheck_gate`
- `workbook_validation`
- `review_status`
- `repair_count`
- `warning_count`
- `overall_status`

## Overall Status Rules

- `fail`
  Use when generation, workbook validation, or postcheck clearly failed, or when the manifest itself is missing/broken.
- `review`
  Use when no hard failure occurred, but approval/postcheck/review findings indicate the run still needs operator attention.
- `pass`
  Use when the run looks operationally clean enough for ordinary delivery follow-up.

## Recommended Follow-up

- `pass`
  Publish, compare, or archive as needed.
- `review`
  Run `docapi review` first, then `docapi repair` only if the findings are deterministic and config-level.
- `fail`
  Debug the run-local artifacts before retrying the batch.
