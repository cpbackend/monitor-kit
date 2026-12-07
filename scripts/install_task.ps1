#Requires -Version 5.1
<#
.SYNOPSIS
  Register MonitorKit as a hidden Windows Scheduled Task.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\install_task.ps1 `
    -WorkDir "C:\tools\monitor-kit" -IntervalMinutes 5

.NOTES
  Uses pythonw.exe so no console window appears. Runs as the current user,
  no admin/UAC prompt. Remove with scripts\remove_task.ps1.
#>
[CmdletBinding()]
param(
    [string]$WorkDir = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path,
    [string]$Pythonw = "",
    [ValidateRange(1, 1440)]
    [int]$IntervalMinutes = 5,
    [string]$TaskName = "MonitorKit"
)

$ErrorActionPreference = "Stop"
$WorkDir = (Resolve-Path $WorkDir).Path
$entry = Join-Path $WorkDir "monitor.py"
if (-not (Test-Path $entry)) {
    throw "monitor.py not found in $WorkDir"
}

if (-not $Pythonw) {
    $venvPythonw = Join-Path $WorkDir ".venv\Scripts\pythonw.exe"
    if (Test-Path $venvPythonw) {
        $Pythonw = $venvPythonw
    } else {
        $cmd = Get-Command "pythonw.exe" -ErrorAction SilentlyContinue
        if (-not $cmd) {
            throw "pythonw.exe not found. Create .venv or pass -Pythonw <full path>."
        }
        $Pythonw = $cmd.Source
    }
}

$action = New-ScheduledTaskAction `
    -Execute $Pythonw `
    -Argument ('"{0}" run' -f $entry) `
    -WorkingDirectory $WorkDir

$trigger = New-ScheduledTaskTrigger `
    -Once -At (Get-Date).AddMinutes(1) `
    -RepetitionInterval (New-TimeSpan -Minutes $IntervalMinutes) `
    -RepetitionDuration (New-TimeSpan -Days 3650)

$settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable `
    -MultipleInstances IgnoreNew

Register-ScheduledTask `
    -TaskName $TaskName `
    -Action $action `
    -Trigger $trigger `
    -Settings $settings `
    -RunLevel Limited `
    -Force | Out-Null

Write-Host "Installed task '$TaskName'"
Write-Host "  pythonw : $Pythonw"
Write-Host "  workdir : $WorkDir"
Write-Host "  every   : $IntervalMinutes minute(s)"
Write-Host ""
Get-ScheduledTask -TaskName $TaskName | Select-Object TaskName, State
