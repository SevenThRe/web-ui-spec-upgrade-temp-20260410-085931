# Glossary Enrichment

Use this reference with `scripts/enrich_project_glossary.py`.

## Purpose

Merge the existing `project_glossary.json` contract with richer terminology from docs and generated workbook outputs.

The enriched output keeps the same high-level shape:

- `tables`
- `columns`
- `fields`
- `lookup`

This lets Writer and Gate flows consume one normalized glossary artifact instead of duplicating incompatible mapping rules.

## Supported evidence families

- base glossary JSON
- structured docs (`--doc`)
- generated workbooks (`--workbook`)
- run directories (`--run-dir`) that contain both `project_glossary.json` and `api_spec.xlsx`

## Structured doc format

Recommended lightweight formats:

```md
- field:functionId = 機能ID
- table:role_groups = 権限グループ
- column:role_groups.groupid = 権限グループID
```

Or a markdown table:

```md
| kind | key | label |
| --- | --- | --- |
| field | menuId | メニューID |
| column | role_groups.groupid | 権限グループID |
```

## Workbook extraction

The script mines labels from:

- `リクエストAPIパラメーター`
- `レスポンスAPIパラメーター`
- `APIシーケンス&DFD` table labels such as `権限グループ(role_groups)`

## Output expectations

- Keep one canonical merged `lookup`.
- Preserve `sources` and `aliases` on each entry for auditability.
- Prefer additive enrichment over silent destructive replacement.
