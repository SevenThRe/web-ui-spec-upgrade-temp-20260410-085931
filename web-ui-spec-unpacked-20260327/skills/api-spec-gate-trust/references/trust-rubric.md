# Trust Rubric

## Approval Checks

- API ID, method, and URL are internally consistent.
- Request and response parameter coverage matches analysis evidence.
- Required vs optional markers are evidence-backed.
- DB/table references are not fabricated.
- Dynamic route expansion resolves to a concrete, intended API.

## Postcheck Checks

- `表紙` API ID matches `api_config.json`.
- Workbook request metadata matches `api_config.json` method and URL.
- `APIシーケンス&DFD` header and request communication match `api_config.json`.
- Workbook does not drop required sheets or hide SQL/DB evidence that must remain visible.

## Blocking Examples

- Missing response hierarchy.
- `○/△` requiredness inverted.
- Sequence communication mismatched from approved contract.
- API ID missing `/api/` where the approved contract includes it.
