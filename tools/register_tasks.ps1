param(
  [string]$RepoRoot
)

$ErrorActionPreference = 'Stop'

$resolvedRepo = if ($RepoRoot) { (Resolve-Path -LiteralPath $RepoRoot).Path } else { (Resolve-Path -LiteralPath (Split-Path -Parent $PSScriptRoot)).Path }

function New-Task {
  param(
    [string]$Name,
    [string]$ScriptPath,
    [string]$Arguments,
    [string]$Schedule
  )

  Write-Host "[TASK] Registering $Name ($Schedule)" -ForegroundColor Cyan
  try {
    Unregister-ScheduledTask -TaskName $Name -Confirm:$false -ErrorAction SilentlyContinue
  }
  catch { }

  $action = New-ScheduledTaskAction -Execute "pwsh.exe" -Argument $Arguments -WorkingDirectory $resolvedRepo
  $trigger = if ($Schedule -eq 'daily') {
    New-ScheduledTaskTrigger -Daily -At 09:10
  }
  else {
    New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At 09:10
  }
  Register-ScheduledTask -TaskName $Name -Action $action -Trigger $trigger -Force | Out-Null
  Write-Host "[OK] Task $Name registered." -ForegroundColor Green
}

$dailyArgs = "-NoProfile -ExecutionPolicy Bypass -File `"$resolvedRepo\\tools\\run_autopilot_scheduled.ps1`" -Verify -Smoke -CI -Limit 1 -Statepack"
New-Task -Name 'VO3LK3R_DAILY_AUTOPILOT' -ScriptPath "$resolvedRepo\\tools\\run_autopilot_scheduled.ps1" -Arguments $dailyArgs -Schedule 'daily'

$weeklyArgs = "-NoProfile -ExecutionPolicy Bypass -File `"$resolvedRepo\\tools\\autopilot_weekly_report.ps1`""
New-Task -Name 'VO3LK3R_WEEKLY_REPORT' -ScriptPath "$resolvedRepo\\tools\\autopilot_weekly_report.ps1" -Arguments $weeklyArgs -Schedule 'weekly'

Write-Host "[DONE] Scheduled tasks updated." -ForegroundColor Green
