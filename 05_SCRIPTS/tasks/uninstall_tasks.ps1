param()

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$logPath = Join-Path $root "01_CORE\monitoring\logs\tasks.log"
$prefix = "VO3LK3R-"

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

$tasks = Get-ScheduledTask -TaskName "$prefix*" -ErrorAction SilentlyContinue
if (-not $tasks) {
  Write-Host "No tasks found with prefix $prefix"
  Write-TaskLog -Event "task_uninstall_none" -Payload @{ prefix = $prefix }
  exit 0
}

foreach ($task in $tasks) {
  Unregister-ScheduledTask -TaskName $task.TaskName -Confirm:$false
  Write-TaskLog -Event "task_uninstalled" -Payload @{
    task_name = $task.TaskName
    task_path = $task.TaskPath
  }
}

Write-Host "Removed $($tasks.Count) task(s) with prefix $prefix"
