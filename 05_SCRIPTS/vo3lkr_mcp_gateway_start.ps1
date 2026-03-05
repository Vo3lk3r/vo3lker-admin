param(
  [int]$Port = 8795
)

$ErrorActionPreference = "Stop"
$root = "C:\Users\volke\Vo3lk3r"
$gatewayDir = Join-Path $root "01_CORE\mcp_gateway"
$logDir = Join-Path $gatewayDir "gateway_logs"
$routerScript = Join-Path $gatewayDir "gateway_router.py"
$pidFile = Join-Path $logDir "gateway.pid"
$outLog = Join-Path $logDir "gateway.out.log"
$errLog = Join-Path $logDir "gateway.err.log"

New-Item -ItemType Directory -Force $logDir | Out-Null
if (-not (Test-Path $routerScript)) {
  throw "Missing gateway router: $routerScript"
}

if (Test-Path $pidFile) {
  try {
    $existingPidValue = [int](Get-Content -Raw $pidFile).Trim()
    Get-Process -Id $existingPidValue -ErrorAction Stop | Out-Null
    Write-Host "Gateway already running (pid=$existingPidValue)."
    exit 0
  }
  catch {
    Remove-Item $pidFile -Force -ErrorAction SilentlyContinue
  }
}

$args = @($routerScript, "--host", "127.0.0.1", "--port", "$Port")
$proc = Start-Process -FilePath "python" -ArgumentList $args -WorkingDirectory $root -RedirectStandardOutput $outLog -RedirectStandardError $errLog -WindowStyle Hidden -PassThru
Set-Content -Path $pidFile -Value $proc.Id -Encoding ascii

$isReady = $false
for ($i = 0; $i -lt 20; $i++) {
  Start-Sleep -Milliseconds 300
  try {
    $resp = Invoke-WebRequest -UseBasicParsing -Uri ("http://127.0.0.1:{0}/api/mcp/status" -f $Port) -TimeoutSec 2
    if ($resp.StatusCode -eq 200) {
      $isReady = $true
      break
    }
  }
  catch {
  }
}

if (-not $isReady) {
  Write-Host "Gateway failed readiness check. Inspect logs:"
  Write-Host " - $outLog"
  Write-Host " - $errLog"
  exit 1
}

Write-Host "MCP gateway started"
Write-Host "PID:" $proc.Id
Write-Host "URL: http://127.0.0.1:$Port/api/mcp/status"
