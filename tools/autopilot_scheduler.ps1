<#
.SYNOPSIS
Autopilot Scheduler - Plant regelmäßige automatisierte Workflow-Läufe
.DESCRIPTION
Erstellt Windows Task Scheduler Jobs für tägliche, wöchentliche und monatliche Autopilot-Läufe
#>

[CmdletBinding()]
param(
  [ValidateSet('Daily', 'Weekly', 'Monthly', 'Quick', 'MasterDaily', 'Master6h', 'MasterQaOnly')]
  [string]$Frequency = 'Daily',

  [string]$Time = '02:00',
  [switch]$Uninstall,
  [switch]$ListTasks,
  [switch]$DryRun
)

$ErrorActionPreference = 'Stop'
$RepoRoot = (Resolve-Path -LiteralPath $PSScriptRoot).Path
$TaskBasePath = 'VO3LK3R\Autopilot'

function New-AutopilotTask {
  param(
    [string]$TaskName,
    [string]$LauncherScript,
    [string]$Mode,
    [string]$TriggerTime,
    [string]$TriggerType = 'Daily'
  )

  Write-Host "Creating Task: $TaskName" -ForegroundColor Cyan

  $TaskPath = "$TaskBasePath\$TaskName"

  # Prüfen ob bereits existiert
  try {
    Get-ScheduledTask -TaskPath "\VO3LK3R\Autopilot\" -TaskName $TaskName -ErrorAction SilentlyContinue | Remove-ScheduledTask -Confirm:$false -ErrorAction SilentlyContinue
  }
  catch {}

  $Action = New-ScheduledTaskAction -Execute "pwsh.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$LauncherScript`" -Mode $Mode"

  switch ($TriggerType) {
    'Daily' {
      $Trigger = New-ScheduledTaskTrigger -Daily -At $TriggerTime
    }
    'Weekly' {
      $Trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday -At $TriggerTime
    }
    'Monthly' {
      $Trigger = New-ScheduledTaskTrigger -Monthly -At $TriggerTime
    }
  }

  $Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -Compatibility Win8 -MultipleInstances IgnoreNew -RestartCount 2 -RestartInterval (New-TimeSpan -Minutes 10) -ExecutionTimeLimit (New-TimeSpan -Hours 2)

  if ($DryRun) {
    Write-Host "[DRY-RUN] Would register task: $TaskName -> Mode=$Mode Trigger=$TriggerType at $TriggerTime" -ForegroundColor Yellow
    return $true
  }

  try {
    Register-ScheduledTask -TaskName $TaskName -TaskPath "\$TaskBasePath\" -Action $Action -Trigger $Trigger -Settings $Settings -Force | Out-Null
    Write-Host "✅ Task created: $TaskName" -ForegroundColor Green
  }
  catch {
    Write-Host "❌ Error creating task: $($_.Exception.Message)" -ForegroundColor Red
    return $false
  }

  return $true
}

function Remove-AutopilotTask {
  param(
    [string]$TaskName
  )

  Write-Host "Removing Task: $TaskName" -ForegroundColor Yellow

  try {
    Get-ScheduledTask -TaskPath "\$TaskBasePath\" -TaskName $TaskName -ErrorAction SilentlyContinue | Remove-ScheduledTask -Confirm:$false
    Write-Host "✅ Task removed: $TaskName" -ForegroundColor Green
  }
  catch {
    Write-Host "⚠️  Task not found or error: $($_.Exception.Message)" -ForegroundColor Yellow
  }
}

function List-AutopilotTasks {
  Write-Host ""
  Write-Host "VO3LK3R Autopilot Tasks:" -ForegroundColor Cyan
  Write-Host ""

  try {
    Get-ScheduledTask -TaskPath "\$TaskBasePath\" -ErrorAction SilentlyContinue | ForEach-Object {
      $lastRun = $_.LastRunTime
      $nextRun = $_.Triggers[0].StartBoundary 2>$null
      Write-Host "  📋 $($_.TaskName)" -ForegroundColor Yellow
      Write-Host "     Last Run: $lastRun" -ForegroundColor Gray
      Write-Host "     Next Run: $nextRun" -ForegroundColor Gray
      Write-Host ""
    }
  }
  catch {
    Write-Host "No tasks found or error accessing tasks" -ForegroundColor Yellow
  }
}

# Admin-Prüfung
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin -and -not $DryRun -and -not $ListTasks) {
  Write-Host "❌ Administrator-Rechte erforderlich!" -ForegroundColor Red
  exit 1
}

Write-Host "╔════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║       VO3LK3R AUTOPILOT SCHEDULER                          ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host ""

if ($ListTasks) {
  List-AutopilotTasks
  exit 0
}

if ($Uninstall) {
  Write-Host "Removing all Autopilot Tasks..." -ForegroundColor Red
  Write-Host ""

  Remove-AutopilotTask -TaskName "Daily_Full"
  Remove-AutopilotTask -TaskName "Weekly_Full"
  Remove-AutopilotTask -TaskName "Daily_Quick"
  Remove-AutopilotTask -TaskName "Monthly_Compliance"
  Remove-AutopilotTask -TaskName "Master_Daily"
  Remove-AutopilotTask -TaskName "Master_6h"
  Remove-AutopilotTask -TaskName "Master_QAOnly"

  try {
    Remove-Item -LiteralPath "HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Schedule\TaskCache\Tree\VO3LK3R" -Recurse -Force -ErrorAction SilentlyContinue
  }
  catch {}

  Write-Host ""
  Write-Host "✅ All tasks uninstalled" -ForegroundColor Green
  exit 0
}

$launcherScript = Join-Path $RepoRoot "autopilot_launcher.ps1"

if (-not (Test-Path $launcherScript)) {
  Write-Host "❌ Launcher script not found: $launcherScript" -ForegroundColor Red
  exit 1
}

Write-Host "Frequency:      $Frequency" -ForegroundColor Yellow
Write-Host "Time:           $Time" -ForegroundColor Yellow
Write-Host "Launcher:       $launcherScript" -ForegroundColor Yellow
Write-Host ""

# Basis-Taskordner erstellen
try {
  $taskFolder = Get-ScheduledTask -TaskPath "\$TaskBasePath\" -ErrorAction SilentlyContinue
  if (-not $taskFolder) {
    & schtasks /create /tn "\$TaskBasePath\Placeholder" /tr "cmd /c exit" /sc once /st 23:59 2>$null
    Start-Sleep -Milliseconds 500
  }
}
catch {}

switch ($Frequency) {
  'Daily' {
    Write-Host "Creating Daily Autopilot Tasks..." -ForegroundColor Cyan
    New-AutopilotTask -TaskName "Daily_Full" -LauncherScript $launcherScript -Mode "Full" -TriggerTime $Time -TriggerType "Daily"
    New-AutopilotTask -TaskName "Daily_Quick" -LauncherScript $launcherScript -Mode "Quick" -TriggerTime "14:00" -TriggerType "Daily"
  }

  'Weekly' {
    Write-Host "Creating Weekly Autopilot Tasks..." -ForegroundColor Cyan
    New-AutopilotTask -TaskName "Weekly_Full" -LauncherScript $launcherScript -Mode "Full" -TriggerTime $Time -TriggerType "Weekly"
  }

  'Monthly' {
    Write-Host "Creating Monthly Autopilot Tasks..." -ForegroundColor Cyan
    New-AutopilotTask -TaskName "Monthly_Compliance" -LauncherScript $launcherScript -Mode "ComplianceOnly" -TriggerTime $Time -TriggerType "Monthly"
  }

  'Quick' {
    Write-Host "Creating Quick Autopilot Task..." -ForegroundColor Cyan
    New-AutopilotTask -TaskName "Quick_ContentBuild" -LauncherScript $launcherScript -Mode "Quick" -TriggerTime $Time -TriggerType "Daily"
  }
  'MasterDaily' {
    Write-Host "Creating Master Daily Task..." -ForegroundColor Cyan
    New-AutopilotTask -TaskName "Master_Daily" -LauncherScript $launcherScript -Mode "MasterDaily" -TriggerTime $Time -TriggerType "Daily"
  }
  'Master6h' {
    Write-Host "Creating Master 6h Task..." -ForegroundColor Cyan
    New-AutopilotTask -TaskName "Master_6h" -LauncherScript $launcherScript -Mode "MasterBatch" -TriggerTime $Time -TriggerType "Daily"
  }
  'MasterQaOnly' {
    Write-Host "Creating Master QA Task..." -ForegroundColor Cyan
    New-AutopilotTask -TaskName "Master_QAOnly" -LauncherScript $launcherScript -Mode "MasterQaOnly" -TriggerTime $Time -TriggerType "Daily"
  }
}

Write-Host ""
Write-Host "╔════════════════════════════════════════════════════════════╗" -ForegroundColor Green
Write-Host "║           ✅ AUTOPILOT SCHEDULER CONFIGURED               ║" -ForegroundColor Green
Write-Host "╚════════════════════════════════════════════════════════════╝" -ForegroundColor Green

List-AutopilotTasks
