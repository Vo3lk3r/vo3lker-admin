param(
  [string]$RepoRoot
)

$ErrorActionPreference = 'Stop'

$names = @('VO3LK3R_DAILY_AUTOPILOT', 'VO3LK3R_WEEKLY_REPORT')

foreach ($name in $names) {
  $task = Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
  if (-not $task) {
    Write-Host "[MISS] $name not registered." -ForegroundColor Yellow
    continue
  }

  $info = [pscustomobject]@{
    Name      = $task.TaskName
    Enabled   = $task.State
    Triggers  = ($task.Triggers | ForEach-Object { $_.ToString() }) -join '; '
    Action    = ($task.Actions | ForEach-Object { ($_.Execute + ' ' + $_.Arguments).Trim() }) -join '; '
    LastRun   = $task.LastRunTime
    LastRes   = $task.LastTaskResult
    NextRun   = $task.NextRunTime
  }
  $info | Format-List
  Write-Host ""
}
