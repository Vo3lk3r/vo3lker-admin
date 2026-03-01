param(
  [string]$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
)

$ErrorActionPreference = "Stop"

$tgXml = Join-Path $RepoRoot "taskscheduler\TelegramSupervisorTask.xml"
$apXml = Join-Path $RepoRoot "taskscheduler\AutopilotSupervisorTask.xml"

Write-Host "Task registration commands (manual run):"
Write-Host ""
Write-Host ("schtasks /Create /TN ""VO3LK3R Telegram Supervisor"" /XML ""{0}"" /F" -f $tgXml)
Write-Host ("schtasks /Create /TN ""VO3LK3R Autopilot Supervisor"" /XML ""{0}"" /F" -f $apXml)
Write-Host ""
Write-Host "Optional immediate start:"
Write-Host "schtasks /Run /TN ""VO3LK3R Telegram Supervisor"""
Write-Host "schtasks /Run /TN ""VO3LK3R Autopilot Supervisor"""
