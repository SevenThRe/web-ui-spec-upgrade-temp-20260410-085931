[CmdletBinding()]
param(
    [switch]$Smoke
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

function Assert-Path {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Path
    )

    if (-not (Test-Path -LiteralPath $Path)) {
        throw "Missing required path: $Path"
    }
}

$requiredPaths = @(
    'AGENTS.md',
    'web-ui-spec/SKILL.md',
    'web-ui-spec/scripts/analyze_code.py',
    'web-ui-spec/scripts/generate_from_template.py',
    'web-ui-spec/scripts/validate_spec.py',
    'skills/web-ui-spec-harness/SKILL.md',
    'harness/feature-list.json',
    'harness/progress.md',
    'harness/session-handoff.md'
)

foreach ($path in $requiredPaths) {
    Assert-Path -Path $path
}

$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    throw 'python is not available on PATH.'
}

$compileTargets = @(
    'web-ui-spec/scripts/analyze_code.py',
    'web-ui-spec/scripts/generate_from_template.py',
    'web-ui-spec/scripts/validate_spec.py'
)

& $python.Source -m py_compile @compileTargets

if ($Smoke) {
    $smokeOutput = Join-Path $repoRoot 'tmp_harness_smoke.xlsx'
    & $python.Source 'web-ui-spec/scripts/generate_from_template.py' 'web-ui-spec/samples/sample_config.json' '-o' $smokeOutput
    & $python.Source 'web-ui-spec/scripts/validate_spec.py' $smokeOutput
}

Write-Host 'Harness initialization passed.'
Write-Host "Repo root : $repoRoot"
Write-Host "Python    : $($python.Source)"
Write-Host 'Next      : read harness/progress.md and harness/feature-list.json'
