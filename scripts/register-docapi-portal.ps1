[CmdletBinding()]
param(
    [string]$TaskName = "DocAPI Portal",
    [string]$Host = "0.0.0.0",
    [int]$Port = 7777,
    [string]$StateDir = "$env:USERPROFILE\.docapi\portal",
    [string]$LogDir = "$env:USERPROFILE\.docapi\portal\logs",
    [switch]$SkipFirewallRule,
    [switch]$StartNow,
    [switch]$Remove
)

$ErrorActionPreference = "Stop"

function Get-DocapiCommandPath {
    $command = Get-Command docapi -ErrorAction SilentlyContinue
    if (-not $command) {
        throw "docapi command not found on PATH. Install docapi first and reopen PowerShell."
    }
    return $command.Source
}

function Ensure-Directory([string]$PathValue) {
    if (-not (Test-Path -LiteralPath $PathValue)) {
        New-Item -ItemType Directory -Path $PathValue -Force | Out-Null
    }
}

if ($Remove) {
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue | Out-Null
    if (-not $SkipFirewallRule) {
        Remove-NetFirewallRule -DisplayName $TaskName -ErrorAction SilentlyContinue | Out-Null
    }
    Write-Host "Removed scheduled task and optional firewall rule for $TaskName"
    exit 0
}

$docapiCommand = Get-DocapiCommandPath
Ensure-Directory -PathValue $StateDir
Ensure-Directory -PathValue $LogDir

$stdoutLog = Join-Path $LogDir "portal-stdout.log"
$stderrLog = Join-Path $LogDir "portal-stderr.log"
$serverCommand = "& '$docapiCommand' server --host $Host --port $Port --state-dir '$StateDir' *> '$stdoutLog' 2> '$stderrLog'"
$action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -Command $serverCommand"
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew

Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings -Description "Run docapi server on login" -Force | Out-Null

if (-not $SkipFirewallRule) {
    $existingRule = Get-NetFirewallRule -DisplayName $TaskName -ErrorAction SilentlyContinue
    if (-not $existingRule) {
        New-NetFirewallRule -DisplayName $TaskName -Direction Inbound -Action Allow -Protocol TCP -LocalPort $Port | Out-Null
    }
}

if ($StartNow) {
    Start-ScheduledTask -TaskName $TaskName
}

Write-Host "DocAPI Portal scheduled task registered."
Write-Host "task_name: $TaskName"
Write-Host "command: $docapiCommand server --host $Host --port $Port --state-dir $StateDir"
Write-Host "stdout_log: $stdoutLog"
Write-Host "stderr_log: $stderrLog"
Write-Host "local_url: http://127.0.0.1:$Port"
