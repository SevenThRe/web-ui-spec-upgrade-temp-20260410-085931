# Multi-Pattern Workbook Validation

Use this reference with `scripts/validate_workbook_patterns.py`.

## Purpose

Combine the baseline deterministic workbook validator with multiple expectation profiles.

This layer keeps the existing `status` / `issues` contract so gates and triage flows can still consume the result, while adding per-pattern evidence for operator review.

## Inputs

- workbook path, or a `--run-dir` containing `api_spec.xlsx`
- optional `api_config.json`, `analysis.json`, and `manifest.json`
- optional custom pattern JSON files

## Built-in profiles

- `manifest_alignment`
  Verifies that key identity cells such as `表紙!C8` and `APIシーケンス&DFD!C9` still align with `manifest.json`.
- `request_parameter_coverage`
  Verifies that request parameter names remain visible in `リクエストAPIパラメーター`.
- `response_parameter_coverage`
  Verifies that response parameter names remain visible in `レスポンスAPIパラメーター`.

## Custom pattern JSON

Recommended schema:

```json
{
  "profiles": [
    {
      "id": "apl-review-title",
      "label": "Review title expectation",
      "checks": [
        {
          "type": "contains",
          "sheet": "APIシーケンス&DFD",
          "cell": "C10",
          "expected": "申請一覧表示API",
          "severity": "warning",
          "code": "sequence_title_contains",
          "message": "Sequence title should reflect the approved API family wording."
        }
      ]
    }
  ]
}
```

Supported check types:

- `equals`
- `contains`
- `regex`
- `present`
- `sheet_contains`
- `sheet_exists`

## Status semantics

- `fail`
  Hard structural failures or pattern checks with `severity=error`
- `review`
  Workbook is structurally usable, but one or more advisory pattern profiles mismatched
- `pass`
  Baseline validation and all evaluated profiles passed

## Operator expectations

- Use built-in profiles for repeatable identity and parameter checks.
- Use custom profile JSON when a workbook family needs additional title, layout, or cell-level expectations.
- Treat `issues` as the gate-compatible flattened view and `pattern_results` as the detailed diagnostic breakdown.
