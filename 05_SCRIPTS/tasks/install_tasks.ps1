param(
  [switch]$RunWithHighestPrivileges
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$logPath = Join-Path $root "01_CORE\monitoring\logs\tasks.log"
$userId = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$runLevel = if ($RunWithHighestPrivileges) { "Highest" } else { "Limited" }

function Write-TaskLog {
  param(
    [string]$Event,
    [hashtable]$Payload
  )
  $row = @{
    time = (Get-Date).ToUniversalTime().ToString("o")
    event = $Event
    payload = $Payload
  } | ConvertTo-Json -Compress
  New-Item -ItemType Directory -Path ([System.IO.Path]::GetDirectoryName($logPath)) -Force | Out-Null
  Add-Content -Path $logPath -Value $row -Encoding utf8
}

$taskDefinitions = @(
  @{
    Name = "VO3LK3R-Agent-Autokill-Watch"
    Script = "05_SCRIPTS\vo3lkr_agent_autokill_watch.ps1"
    Kind = "watcher"
  },
  @{
    Name = "VO3LK3R-Agent-Violation-Watch"
    Script = "05_SCRIPTS\vo3lkr_agent_watch.ps1"
    Kind = "watcher"
  },
  @{
    Name = "VO3LK3R-Incident-Watch"
    Script = "05_SCRIPTS\vo3lkr_incident_watch.ps1"
    Kind = "watcher"
  },
  @{
    Name = "VO3LK3R-Daily-Report"
    Script = "05_SCRIPTS\vo3lkr_daily_report.ps1"
    Kind = "daily"
  }
)

foreach ($task in $taskDefinitions) {
  $scriptPath = Join-Path $root $task.Script
  if (-not (Test-Path $scriptPath -PathType Leaf)) {
    Write-TaskLog -Event "task_install_missing_script" -Payload @{
      task_name = $task.Name
      script = $scriptPath
    }
    throw "Missing script for task $($task.Name): $scriptPath"
  }

  $action = New-ScheduledTaskAction `
    -Execute "pwsh.exe" `
    -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$scriptPath`"" `
    -WorkingDirectory $root

  if ($task.Kind -eq "watcher") {
    $trigger = New-ScheduledTaskTrigger -Daily -At "00:00"
    $trigger.Repetition.Interval = "PT1M"
    $trigger.Repetition.Duration = "P1D"
  } else {
    $trigger = New-ScheduledTaskTrigger -Daily -At "09:00"
  }

  $principal = New-ScheduledTaskPrincipal -UserId $userId -LogonType Interactive -RunLevel $runLevel
  $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries

  Register-ScheduledTask `
    -TaskName $task.Name `
    -Action $action `
    -Trigger $trigger `
    -Principal $principal `
    -Settings $settings `
    -Force | Out-Null

  Write-TaskLog -Event "task_installed" -Payload @{
    task_name = $task.Name
    script = $task.Script
    run_level = $runLevel
    trigger_kind = $task.Kind
  }
}

Write-Host "Task installation complete."
