[CmdletBinding()]
param(
    [string]$ManifestPath = "",
    [string[]]$Target,
    [switch]$Json,
    [switch]$PurgeExtras
)

$ErrorActionPreference = "Stop"

if (-not $ManifestPath) {
    $ManifestPath = Join-Path $PSScriptRoot "docapi_managed_surfaces.json"
}

function Resolve-RepoRoot {
    return (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
}

function Get-ExcludedDirArgs {
    return @("__pycache__", ".pytest_cache", "node_modules", "dist", "build", ".git", ".venv")
}

function Get-ExcludedDirNames {
    return Get-ExcludedDirArgs
}

function Test-IsSuccessRoboCode([int]$Code) {
    return $Code -lt 8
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

function Remove-ManagedExtraFiles {
    param(
        [string]$SourcePath,
        [string]$DestinationPath,
        [string]$SurfaceRoot
    )

    if (-not (Test-Path -LiteralPath $DestinationPath)) {
        return @()
    }

    $sourceFiles = @{}
    if (Test-Path -LiteralPath $SourcePath) {
        foreach ($file in Get-ManagedFiles $SourcePath) {
            $relative = $file.FullName.Substring($SourcePath.Length).TrimStart('\')
            $sourceFiles[$relative] = $true
        }
    }

    $removed = @()
    foreach ($file in Get-ManagedFiles $DestinationPath) {
        $relative = $file.FullName.Substring($DestinationPath.Length).TrimStart('\')
        if ($sourceFiles.ContainsKey($relative)) {
            continue
        }
        if (-not $file.FullName.StartsWith($DestinationPath, [System.StringComparison]::OrdinalIgnoreCase)) {
            throw "Refusing to purge outside managed destination: $($file.FullName)"
        }
        if (-not $file.FullName.StartsWith($SurfaceRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
            throw "Refusing to purge outside managed target root: $($file.FullName)"
        }
        Remove-Item -LiteralPath $file.FullName -Force
        $removed += $relative
    }

    $excluded = Get-ExcludedDirNames
    $directories = Get-ChildItem -LiteralPath $DestinationPath -Recurse -Directory |
        Sort-Object { $_.FullName.Length } -Descending
    foreach ($dir in $directories) {
        $relativeDir = $dir.FullName.Substring($DestinationPath.Length).TrimStart('\')
        if ([string]::IsNullOrWhiteSpace($relativeDir)) {
            continue
        }
        $segments = $relativeDir.Split('\')
        if (($segments | Where-Object { $excluded -contains $_ }).Count -gt 0) {
            continue
        }
        if ((Get-ChildItem -LiteralPath $dir.FullName -Force | Measure-Object).Count -eq 0) {
            Remove-Item -LiteralPath $dir.FullName -Force
        }
    }

    return $removed
}

$repoRoot = Resolve-RepoRoot
$manifest = Get-Content -LiteralPath $ManifestPath -Raw | ConvertFrom-Json
$targetNames = if ($Target -and $Target.Count -gt 0) { $Target } else { @($manifest.targets | ForEach-Object { $_.name }) }
$results = @()

foreach ($surface in $manifest.targets) {
    if ($targetNames -notcontains [string]$surface.name) {
        continue
    }

    $surfaceRoot = [System.IO.Path]::GetFullPath([string]$surface.root)
    if (-not (Test-Path -LiteralPath $surfaceRoot)) {
        throw "Managed target root does not exist: $surfaceRoot"
    }

    foreach ($entry in $surface.entries) {
        $sourcePath = [System.IO.Path]::GetFullPath((Join-Path $repoRoot ([string]$entry.source)))
        $destinationPath = [System.IO.Path]::GetFullPath((Join-Path $surfaceRoot ([string]$entry.destination)))
        if (-not $destinationPath.StartsWith($surfaceRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
            throw "Refusing to sync outside managed target root: $destinationPath"
        }
        if (-not (Test-Path -LiteralPath $sourcePath)) {
            throw "Managed source path does not exist: $sourcePath"
        }

        if ([string]$entry.type -eq "file") {
            $destinationDir = Split-Path -Parent $destinationPath
            if (-not (Test-Path -LiteralPath $destinationDir)) {
                New-Item -ItemType Directory -Path $destinationDir -Force | Out-Null
            }
            Copy-Item -LiteralPath $sourcePath -Destination $destinationPath -Force
            $results += [pscustomobject]@{
                target = [string]$surface.name
                type = "file"
                source = $sourcePath
                destination = $destinationPath
                status = "copied"
            }
            continue
        }

        if (-not (Test-Path -LiteralPath $destinationPath)) {
            New-Item -ItemType Directory -Path $destinationPath -Force | Out-Null
        }
        $excludedDirs = Get-ExcludedDirArgs
        $robocopyArgs = @(
            $sourcePath,
            $destinationPath,
            "/E",
            "/R:1",
            "/W:1",
            "/NFL",
            "/NDL",
            "/NJH",
            "/NJS",
            "/NP",
            "/XD"
        ) + $excludedDirs + @("/XF", "*.pyc", "*.pyo")
        & robocopy @robocopyArgs | Out-Null
        $code = $LASTEXITCODE
        if (-not (Test-IsSuccessRoboCode $code)) {
            throw "robocopy failed for $sourcePath -> $destinationPath (exit=$code)"
        }
        $results += [pscustomobject]@{
            target = [string]$surface.name
            type = "dir"
            source = $sourcePath
            destination = $destinationPath
            status = "synced"
            robocopy_exit = $code
            purged_extra_files = @()
        }

        if ($PurgeExtras) {
            $removed = Remove-ManagedExtraFiles -SourcePath $sourcePath -DestinationPath $destinationPath -SurfaceRoot $surfaceRoot
            $results[-1].purged_extra_files = $removed
            if ($removed.Count -gt 0) {
                $results[-1].status = "synced_and_purged"
            }
        }
    }
}

if ($Json) {
    [pscustomobject]@{
        repo_root = $repoRoot
        manifest = (Resolve-Path $ManifestPath).Path
        results = $results
    } | ConvertTo-Json -Depth 6
} else {
    Write-Host "repo_root: $repoRoot"
    Write-Host "manifest: $ManifestPath"
    foreach ($item in $results) {
        Write-Host ("[{0}] {1} {2} -> {3}" -f $item.target, $item.status, $item.source, $item.destination)
    }
}
