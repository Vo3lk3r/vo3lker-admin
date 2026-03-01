param(
  [string]$Endpoint = "http://127.0.0.1:8787/health"
)

$ErrorActionPreference = "Stop"

try {
  $resp = Invoke-RestMethod -Uri $Endpoint -Method Get -TimeoutSec 5
  $ok = $false
  if ($null -ne $resp.ok) { $ok = [bool]$resp.ok }
  if ($ok) {
    Write-Host "[OK] Broker health endpoint is healthy." -ForegroundColor Green
    Write-Host ($resp | ConvertTo-Json -Depth 5) -ForegroundColor DarkGray
    exit 0
  }
  Write-Host "[FAIL] Broker health endpoint responded but ok=false." -ForegroundColor Red
  Write-Host ($resp | ConvertTo-Json -Depth 5) -ForegroundColor Red
  exit 2
}
catch {
  Write-Host "[FAIL] Broker healthcheck failed: $($_.Exception.Message)" -ForegroundColor Red
  exit 2
}
