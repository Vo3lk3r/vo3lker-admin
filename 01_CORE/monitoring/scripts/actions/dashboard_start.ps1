param()

$ErrorActionPreference = "Stop"

$Root = "C:\Users\volke\Vo3lk3r"
$MonitoringRoot = Join-Path $Root "01_CORE\monitoring"
$RunnerLog = Join-Path $MonitoringRoot "logs\runner.log"
$Script = Join-Path $MonitoringRoot "scripts\start_dashboard.ps1"

try {
  $out = & pwsh -NoProfile -File $Script
  $exitCode = $LASTEXITCODE
  Add-Content -Path $RunnerLog -Value "$(Get-Date -Format o) action=dashboard_start exit=$exitCode"
  $out
  exit $exitCode
} catch {
  Add-Content -Path $RunnerLog -Value "$(Get-Date -Format o) action=dashboard_start error=$($_.Exception.Message)"
  Write-Error $_.Exception.Message
  exit 1
}
