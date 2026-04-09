[CmdletBinding()]
param(
    [string]$ManifestPath = "",
    [string[]]$Target,
    [switch]$Json
)

$ErrorActionPreference = "Stop"

if (-not $ManifestPath) {
    $ManifestPath = Join-Path $PSScriptRoot "docapi_managed_surfaces.json"
}

function Resolve-RepoRoot {
    return (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
}

function Get-ExcludedDirNames {
    return @("__pycache__", ".pytest_cache", "node_modules", "dist", "build", ".git", ".venv")
}

function Get-ManagedFiles([string]$BasePath) {
    $excluded = Get-ExcludedDirNames
    Get-ChildItem -LiteralPath $BasePath -Recurse -File | Where-Object {
        $include = $true
        foreach ($segment in $_.FullName.Substring($BasePath.Length).TrimStart('\').Split('\')) {
            if ($excluded -contains $segment) {
                $include = $false
                break
            }
        }
        if (-not $include) {
            return $false
        }
        return -not ($_.Name -like "*.pyc" -or $_.Name -like "*.pyo")
    }
}

function Get-RelativeHashMap([string]$Path, [string]$Kind) {
    $map = @{}
    if (-not (Test-Path -LiteralPath $Path)) {
        return $map
    }
    if ($Kind -eq "file") {
        $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $Path).Hash
        $map[""] = $hash
        return $map
    }
    foreach ($file in Get-ManagedFiles $Path) {
        $relative = $file.FullName.Substring($Path.Length).TrimStart('\')
        $map[$relative] = (Get-FileHash -Algorithm SHA256 -LiteralPath $file.FullName).Hash
    }
    return $map
}

$repoRoot = Resolve-RepoRoot
$manifest = Get-Content -LiteralPath $ManifestPath -Raw | ConvertFrom-Json
$targetNames = if ($Target -and $Target.Count -gt 0) { $Target } else { @($manifest.targets | ForEach-Object { $_.name }) }
$surfaceResults = @()

foreach ($surface in $manifest.targets) {
    if ($targetNames -notcontains [string]$surface.name) {
        continue
    }

    $surfaceRoot = [System.IO.Path]::GetFullPath([string]$surface.root)
    $surfaceEntries = @()
    foreach ($entry in $surface.entries) {
        $sourcePath = [System.IO.Path]::GetFullPath((Join-Path $repoRoot ([string]$entry.source)))
        $destinationPath = [System.IO.Path]::GetFullPath((Join-Path $surfaceRoot ([string]$entry.destination)))
        $sourceMap = Get-RelativeHashMap $sourcePath ([string]$entry.type)
        $destinationMap = Get-RelativeHashMap $destinationPath ([string]$entry.type)

        $missing = @()
        $changed = @()
        $extra = @()

        foreach ($key in $sourceMap.Keys) {
            if (-not $destinationMap.ContainsKey($key)) {
                $missing += $key
                continue
            }
            if ($destinationMap[$key] -ne $sourceMap[$key]) {
                $changed += $key
            }
        }
        foreach ($key in $destinationMap.Keys) {
            if (-not $sourceMap.ContainsKey($key)) {
                $extra += $key
            }
        }

        $entryStatus = if ($missing.Count -eq 0 -and $changed.Count -eq 0 -and $extra.Count -eq 0) { "in_sync" } else { "drift" }
        $surfaceEntries += [pscustomobject]@{
            source = [string]$entry.source
            destination = [string]$entry.destination
            type = [string]$entry.type
            status = $entryStatus
            missing = $missing
            changed = $changed
            extra = $extra
        }
    }

    $surfaceStatus = if ($surfaceEntries.Where({ $_.status -eq "drift" }).Count -gt 0) { "drift" } else { "in_sync" }
    $surfaceResults += [pscustomobject]@{
        target = [string]$surface.name
        root = $surfaceRoot
        status = $surfaceStatus
        entries = $surfaceEntries
    }
}

$overall = if ($surfaceResults.Where({ $_.status -eq "drift" }).Count -gt 0) { "drift" } else { "in_sync" }

if ($Json) {
    [pscustomobject]@{
        repo_root = $repoRoot
        manifest = (Resolve-Path $ManifestPath).Path
        status = $overall
        targets = $surfaceResults
    } | ConvertTo-Json -Depth 8
} else {
    Write-Host "repo_root: $repoRoot"
    Write-Host "manifest: $ManifestPath"
    Write-Host "status: $overall"
    foreach ($surface in $surfaceResults) {
        Write-Host ("[{0}] {1}" -f $surface.target, $surface.status)
        foreach ($entry in $surface.entries) {
            Write-Host ("  - {0} {1} -> {2}" -f $entry.status, $entry.source, $entry.destination)
            foreach ($item in $entry.missing) {
                $label = if ($item -ne "") { $item } else { "(file)" }
                Write-Host ("      missing: {0}" -f $label)
            }
            foreach ($item in $entry.changed) {
                $label = if ($item -ne "") { $item } else { "(file)" }
                Write-Host ("      changed: {0}" -f $label)
            }
            foreach ($item in $entry.extra) {
                $label = if ($item -ne "") { $item } else { "(file)" }
                Write-Host ("      extra: {0}" -f $label)
            }
        }
    }
}

if ($overall -eq "drift") {
    exit 1
}
