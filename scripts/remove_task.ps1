<#
.SYNOPSIS
  Remove the MonitorKit scheduled task.
#>
[CmdletBinding()]
param([string]$TaskName = "MonitorKit")

$ErrorActionPreference = "Stop"
$task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if (-not $task) {
    Write-Host "Task '$TaskName' does not exist."
    return
}
Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
Write-Host "Removed task '$TaskName'."
