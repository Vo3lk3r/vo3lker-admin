param()

$ErrorActionPreference = "Stop"

$Root = "C:\Users\volke\Vo3lk3r"
$MonitoringRoot = Join-Path $Root "01_CORE\monitoring"
$LogsDir = Join-Path $MonitoringRoot "logs"
$TrustLog = Join-Path $LogsDir "trust.log"
$PortFile = Join-Path $LogsDir "port.txt"

$port = 8787
if (Test-Path $PortFile) {
  $raw = (Get-Content $PortFile -ErrorAction SilentlyContinue).Trim()
  if ($raw -match "^\d+$") { $port = [int]$raw }
}

try {
  $res = Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:$port/api/trust/recompute" -TimeoutSec 8
  Add-Content -Path $TrustLog -Value "$(Get-Date -Format o) action=trust_update score=$($res.trust_score)"
  $res | ConvertTo-Json -Depth 6
  exit 0
} catch {
  Add-Content -Path $TrustLog -Value "$(Get-Date -Format o) action=trust_update error=$($_.Exception.Message)"
  Write-Error $_.Exception.Message
  exit 1
}
