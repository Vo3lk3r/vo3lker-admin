param(
  [string]$TaskName = "Vo3lk3r Automation Starter Broker"
)

$ErrorActionPreference = "Stop"

$existing = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if (-not $existing) {
  Write-Host "Task not installed: $TaskName"
  exit 0
}

Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false | Out-Null
Write-Host "Task removed: $TaskName"
