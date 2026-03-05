param()

$ErrorActionPreference = "Stop"

$Root = "C:\Users\volke\Vo3lk3r"
$MonitoringRoot = Join-Path $Root "01_CORE\monitoring"
$LogsDir = Join-Path $MonitoringRoot "logs"
$RunnerLog = Join-Path $LogsDir "runner.log"
$BackupLog = Join-Path $LogsDir "backup.log"

try {
  $stamp = Get-Date -Format o
  Add-Content -Path $BackupLog -Value "$stamp backup_snapshot marker=created"
  Add-Content -Path $RunnerLog -Value "$stamp action=backup_snapshot exit=0"
  Write-Output "backup_snapshot marker written"
  exit 0
} catch {
  Add-Content -Path $RunnerLog -Value "$(Get-Date -Format o) action=backup_snapshot error=$($_.Exception.Message)"
  Write-Error $_.Exception.Message
  exit 1
}
