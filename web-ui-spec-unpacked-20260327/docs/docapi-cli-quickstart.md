# docapi CLI Quickstart

This document explains how to install and run the current `docapi` CLI on another machine.

## Current Product Scope

The current CLI is a Python package that provides a `docapi` command.

Today it can:
- initialize reusable user defaults via `docapi init`
- view or update reusable user defaults via `docapi config`
- provide a user-facing end-to-end entrypoint via `docapi run`
- list recent outputs via `docapi runs`
- execute approval/postcheck gate flows through `docapi gate`
- verify environment health via either `docapi health` or `docapi doctor`
- scan a backend package, path, or API route and list candidate endpoints
- let the operator choose one API
- generate `scan.json`, `analysis.json`, deterministic `api_config.json`, `quality_report.json`, and `manifest.json`
- export `api_spec.xlsx` and `export.json` from `docapi generate`
- run dual-judge `approve` gates (`approval_trust.json`, `approval_quality.json`, `approval_gate.json`)
- run dual-judge `postcheck` gates (`postcheck_snapshot.json`, `postcheck_trust.json`, `postcheck_quality.json`, `postcheck_gate.json`)
- keep provider mode optional with deterministic no-model fallback (`provider=none`)
- support local Ollama or OpenAI-hosted Codex/OpenAI judges through the provider layer
- verify packaged runtime health with `docapi health`
- check for and apply wheel-based updates with `docapi self-update`
- generate release assets for maintainers with `docapi release`

Current limitations:
- no standalone `exe`
- no full guided project bootstrap beyond the lightweight `docapi init` setup wizard
- no automatic provider recovery when local model services are offline

## Prerequisites

- Python 3.10 or newer
- access to the backend source tree you want to scan
- optional access to the frontend source tree if you want frontend call evidence

## Install

From a GitHub release wheel:

```powershell
python -m pip install https://github.com/SevenThRe/docapi-tools/releases/download/v0.1.0/docapi_tools-0.1.0-py3-none-any.whl
```

If you are working from source instead:

```powershell
cd C:\path\to\docapi-tools
python -m pip install -e .
```

If `docapi` is not found after install, the user Scripts directory may not be on `PATH`.

On Windows PowerShell, you can add it for the current shell:

```powershell
$userBase = python -c "import site; print(site.USER_BASE)"
$userScripts = Join-Path $userBase "Scripts"
$env:Path = "$userScripts;$env:Path"
```

Then verify:

```powershell
docapi --version
docapi scan --help
docapi health
```

To check for a packaged update:

```powershell
docapi self-update --manifest https://github.com/SevenThRe/docapi-tools/releases/download/v0.1.0/release-manifest.json --check
```

## How To Specify Scan Scope

The CLI uses explicit target modes. A user on any machine passes paths for their own environment.

### 1. Scan by package

Use this when you know the Java package name.

```powershell
docapi scan ^
  --package jp.co.fminc.socia.aplAprList ^
  --back-root D:\work\my-backend\src\main\java
```

Notes:
- `--back-root` is required for `--package`
- the package name is converted to a relative path under `--back-root`

### 2. Scan by path

Use this when you want the easiest cross-machine mode.

```powershell
docapi scan ^
  --path D:\work\my-backend\src\main\java\jp\co\fminc\socia\aplAprList
```

Notes:
- for `--path`, the CLI tries to infer the backend root from `src/main/java`
- this is usually the best option for another developer's machine because it avoids forcing them to know the exact Java source root separately

### 3. Scan by API route

Use this when you know the route already.

```powershell
docapi scan ^
  --api /api/aplAprList/show ^
  --back-root D:\work\my-backend\src\main\java
```

Notes:
- `--back-root` is required for `--api`
- the CLI searches controllers under that backend root

## Useful Options

- `--front-root <path>`: optional frontend source root for usage evidence
- `--output-dir <path>`: where run artifacts should be created
- `--pick <n>`: choose a candidate index non-interactively
- `--yes`: skip confirmation prompts
- `--non-interactive`: fail instead of prompting when user input is needed
- `--engine heuristic|gitnexus|hybrid`: analysis engine choice
- `--quality-gate off|report|strict`: quality control mode for generated `api_config.json`
- `--provider none|ollama|openai`: provider mode override
- `--provider-config <path>`: explicit provider config path
- `--ai-gate off|report|strict`: automatically run approval and postcheck gates during `generate`

### OpenAI / Codex Provider

If you want AI judge stages without running Ollama locally, `docapi` supports two configuration paths.

Recommended when you already use Codex:

- endpoint/model from `~/.codex/config.toml`
- API key from `~/.codex/auth.json`

With that setup, no extra `OPENAI_API_KEY` export is required.

Fallback environment-variable setup:

```powershell
$env:OPENAI_API_KEY = "sk-..."
```

Optional:

```powershell
$env:OPENAI_PROJECT = "proj_..."
$env:OPENAI_ORG_ID = "org_..."
```

Then either:

```powershell
docapi approve --run-dir D:\tmp\docapi-out\20260408-000000_post_api_example_show --provider openai
```

or set `provider_config.json` to:

```json
{
  "provider": "openai",
  "openai": {
    "base_url": "https://api.openai.com/v1",
    "model": "gpt-5-codex",
    "timeout_sec": 60,
    "api_key_env": "OPENAI_API_KEY",
    "organization_env": "OPENAI_ORG_ID",
    "project_env": "OPENAI_PROJECT"
  }
}
```

Priority order is:

1. `--provider-config <path>`
2. `%USERPROFILE%\\.docapi\\provider_config.json` or `~/.docapi/provider_config.json`
3. derived Codex settings from `~/.codex/config.toml`
4. bundled repo/package defaults

For OpenAI credentials, the runtime resolves:

1. the env var named by `openai.api_key_env`
2. `~/.codex/auth.json` key `OPENAI_API_KEY`

Generated `manifest.json` records both `provider.config_source` and `provider.openai.auth_source`, so you can verify whether a run used env credentials or Codex auth.

## Common Commands

### Recommended user flow

Initialize user defaults once:

```powershell
docapi init
```

When run in a normal terminal, `docapi init` behaves like a small setup wizard:

- detects reusable provider settings from the current machine when possible
- lets you save default back/front roots and output directory
- saves a reusable `cli_config.json` under `DOCAPI_HOME`
- prints the next recommended commands after setup

Then the normal day-to-day flow becomes:

```powershell
docapi run --api /api/aplAprList/show
docapi runs
docapi gate --latest
```

If you later want to inspect or change saved defaults without re-running setup:

```powershell
docapi config
docapi config --output-dir D:\tmp\docapi-out --provider openai
docapi config --unset project_glossary
```

`docapi run` is the user-facing alias for the existing end-to-end `generate` flow.  
The older engineering-stage commands such as `scan`, `analyze`, `draft`, and `generate`
are still available for advanced usage, but they are no longer the only way to operate the tool.

### Scan only

```powershell
docapi scan --path D:\work\my-backend\src\main\java\jp\co\fminc\socia\aplAprList
```

### Analyze one selected API and write run artifacts

```powershell
docapi analyze ^
  --path D:\work\my-backend\src\main\java\jp\co\fminc\socia\aplAprList ^
  --pick 1 ^
  --yes ^
  --non-interactive ^
  --output-dir D:\tmp\docapi-out
```

### Generate the full end-to-end artifact set (including workbook)

```powershell
docapi generate ^
  --path D:\work\my-backend\src\main\java\jp\co\fminc\socia\aplAprList ^
  --pick 1 ^
  --yes ^
  --non-interactive ^
  --ai-gate report ^
  --output-dir D:\tmp\docapi-out
```

Equivalent user-facing command:

```powershell
docapi run ^
  --path D:\work\my-backend\src\main\java\jp\co\fminc\socia\aplAprList ^
  --pick 1 ^
  --yes ^
  --non-interactive ^
  --ai-gate report ^
  --output-dir D:\tmp\docapi-out
```

### Run approval gates on a generated run directory

```powershell
docapi approve --run-dir D:\tmp\docapi-out\20260408-000000_post_api_example_show
```

### Run postcheck gates on a generated run directory

```powershell
docapi postcheck --run-dir D:\tmp\docapi-out\20260408-000000_post_api_example_show
```

### Run both gate stages against the latest run

```powershell
docapi gate --latest
```

### List recent run directories

```powershell
docapi runs
```

## Output Artifacts

Each selected API gets its own run directory:

```text
YYYYMMDD-HHMMSS_<sanitized_api_id>/
  manifest.json
  scan.json
  analysis.json
  api_config.json
  quality_report.json
  api_spec.xlsx
  export.json
  approval_trust.json            # after `docapi approve`
  approval_quality.json          # after `docapi approve`
  approval_gate.json             # after `docapi approve`
  postcheck_snapshot.json        # after `docapi postcheck`
  postcheck_trust.json           # after `docapi postcheck`
  postcheck_quality.json         # after `docapi postcheck`
  postcheck_gate.json            # after `docapi postcheck`
  audit.jsonl                      # only when provider is enabled
  llm/
    prompts/*.md                  # only when provider is enabled
    responses/*.json              # only when provider is enabled
    decisions/*.json              # only when provider is enabled
```

These artifacts are designed to be portable and auditable. They do not depend on your machine-specific paths except for the source roots that were used during the run and recorded in metadata.

## Cross-Machine Expectations

The CLI is portable across machines if the user provides their own source paths.

What changes between machines:
- the backend path
- the frontend path
- the output directory
- whether the user Scripts directory is on `PATH`

What should not change:
- CLI arguments
- artifact names
- candidate selection behavior
- baseline JSON contracts
- quality report schema
- workbook filename (`api_spec.xlsx`) when export succeeds

## Known Current Limitations

- No standalone installer or packaged `exe`
- No first-run setup wizard yet
- Provider-backed enhancement still depends on the user's local provider setup

Installability, GitHub-hosted wheel distribution, and self-update are now available through the Python package workflow.
