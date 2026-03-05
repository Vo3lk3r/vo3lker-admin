param(
  [Parameter(Mandatory = $true)]
  [string]$TaskJson
)

$ErrorActionPreference = "Stop"

$Root = "C:\Users\volke\Vo3lk3r"
$MonitoringRoot = Join-Path $Root "01_CORE\monitoring"
$LogsDir = Join-Path $MonitoringRoot "logs"
$RunnerLog = Join-Path $LogsDir "runner.log"

try {
  $task = $TaskJson | ConvertFrom-Json -Depth 20
  Add-Content -Path $RunnerLog -Value "$(Get-Date -Format o) event=automation_worker task_id=$($task.id) status=running"

  Start-Sleep -Milliseconds 300

  Add-Content -Path $RunnerLog -Value "$(Get-Date -Format o) event=automation_worker task_id=$($task.id) status=done"
  Write-Output "automation_worker done"
  exit 0
} catch {
  Add-Content -Path $RunnerLog -Value "$(Get-Date -Format o) event=automation_worker status=error message=$($_.Exception.Message)"
  Write-Error $_.Exception.Message
  exit 1
}
