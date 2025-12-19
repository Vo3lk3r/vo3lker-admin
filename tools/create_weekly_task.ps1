# PowerShell snippet to create a scheduled task for the weekly report
# Name: VO3LK3R_WEEKLY_REPORT
# Trigger: Weekly, Sunday 09:10, only when user is logged on
# Action: Run autopilot_weekly_report.ps1, log output to output/autopilot_scheduled/weekly_<ts>.log

$TaskName = 'VO3LK3R_WEEKLY_REPORT'
$Script = Join-Path $PSScriptRoot 'autopilot_weekly_report.ps1'
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$LogDir = Join-Path $RepoRoot 'output/autopilot_scheduled'
if (!(Test-Path $LogDir)) { New-Item -ItemType Directory -Path $LogDir | Out-Null }
$Action = "pwsh -NoProfile -ExecutionPolicy Bypass -File `"$Script`" -RepoRoot `"$RepoRoot`" | Tee-Object -FilePath `"$LogDir\weekly_$(Get-Date -Format yyyy-MM-dd_HHmmss).log`""

$Trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At 09:10
$Principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive
$ActionObj = New-ScheduledTaskAction -Execute 'pwsh.exe' -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$Script`" -RepoRoot `"$RepoRoot`" | Tee-Object -FilePath `"$LogDir\weekly_$(Get-Date -Format yyyy-MM-dd_HHmmss).log`""

Register-ScheduledTask -TaskName $TaskName -Trigger $Trigger -Action $ActionObj -Principal $Principal -Description 'Generate Vo3lk3r weekly autopilot report' -Force
Write-Host "Scheduled task '$TaskName' created."
