[CmdletBinding()]
param(
  [Parameter(Position = 0)]
  [ValidateSet("run", "install", "command")]
  [string]$Mode = "run",

  [Parameter(ValueFromRemainingArguments = $true)]
  [string[]]$Args
)

$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$venvDir = Join-Path $repoRoot ".venv"
$venvPython = Join-Path $venvDir "Scripts\python.exe"
$venvDocApi = Join-Path $venvDir "Scripts\docapi.exe"

function Ensure-Venv {
  if (-not (Test-Path $venvPython)) {
    & python -m venv $venvDir
  }
}

function Ensure-EditableInstall {
  Ensure-Venv
  if (-not (Test-Path $venvDocApi)) {
    & $venvPython -m pip install -e $repoRoot
  }
}

function Install-Editable {
  Ensure-Venv
  & $venvPython -m pip install -e $repoRoot
}

switch ($Mode) {
  "run" {
    & python -m scripts.docapi_cli @Args
    break
  }
  "install" {
    Install-Editable
    Write-Host "local editable install complete"
    Write-Host "python: $venvPython"
    Write-Host "docapi: $venvDocApi"
    Write-Host ""
    Write-Host "Examples:"
    Write-Host "  $venvDocApi doctor"
    Write-Host "  $venvDocApi alias list"
    break
  }
  "command" {
    Ensure-EditableInstall
    & $venvDocApi @Args
    break
  }
}
