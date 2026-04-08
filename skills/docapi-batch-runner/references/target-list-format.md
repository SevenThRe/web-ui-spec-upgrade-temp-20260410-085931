# Target List Format

Use this reference with `scripts/plan_docapi_batch.py`.

## Supported input styles

The planner accepts either repeated `--target` flags or a file passed by `--targets-file`.

## Repeated flags

Use explicit prefixes:

- `api:/api/example/show`
- `package:jp.co.fminc.socia.aplAprList`
- `path:C:\work\back\src\main\java\jp\co\fminc\socia\aplAprList`

## Text file

One target per line. Blank lines and `# comments` are ignored.

Examples:

```text
api /api/gaibuDataTorikomiSyainKoumoku/show
package jp.co.fminc.socia.aplAprList
path C:\work\back\src\main\java\jp\co\fminc\socia\aplAprList
```

If a line has no explicit mode token, the planner uses `--default-mode`.

## JSON file

Use either a string array or an object array.

String array example:

```json
[
  "api:/api/gaibuDataTorikomiSyainKoumoku/show",
  "package:jp.co.fminc.socia.aplAprList"
]
```

Object array example:

```json
[
  { "mode": "api", "value": "/api/gaibuDataTorikomiSyainKoumoku/show" },
  { "mode": "package", "value": "jp.co.fminc.socia.aplAprList", "pick": 1, "serial": false },
  { "mode": "path", "value": "C:\\work\\back\\src\\main\\java\\jp\\co\\fminc\\socia\\aplAprList" }
]
```

## Candidate selection

Use `pick` when a `package` or `path` target may produce multiple scan candidates and the batch must stay non-interactive.

- Per-target: JSON object field `pick`
- Global default: planner flag `--default-pick 1`

The planner writes `--pick <N>` into generated commands when a pick value is available.

## Wave planning rules

- Default wave size is 3.
- Targets marked `serial=true` get their own wave.
- The planner also isolates fragile `gaibuDataTorikomi*` targets automatically.

## Output

The planner writes a JSON plan with:

- normalized targets
- wave assignments
- Windows command strings for each run
- optional sequential PowerShell script with wave comments
