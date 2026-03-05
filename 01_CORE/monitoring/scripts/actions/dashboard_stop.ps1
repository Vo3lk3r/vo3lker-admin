param()

$ErrorActionPreference = "Stop"

$Root = "C:\Users\volke\Vo3lk3r"
$MonitoringRoot = Join-Path $Root "01_CORE\monitoring"
$RunnerLog = Join-Path $MonitoringRoot "logs\runner.log"
$Script = Join-Path $MonitoringRoot "scripts\stop_dashboard.ps1"

try {
  $out = & pwsh -NoProfile -File $Script
  $exitCode = $LASTEXITCODE
  Add-Content -Path $RunnerLog -Value "$(Get-Date -Format o) action=dashboard_stop exit=$exitCode"
  $out
  exit $exitCode
} catch {
  Add-Content -Path $RunnerLog -Value "$(Get-Date -Format o) action=dashboard_stop error=$($_.Exception.Message)"
  Write-Error $_.Exception.Message
  exit 1
}
