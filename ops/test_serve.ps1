[CmdletBinding()]
param(
  [int]$Port = 8787,
  [int]$TimeoutSec = 5,
  [string]$RepoRoot = ""
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = if ($RepoRoot) { (Resolve-Path -LiteralPath $RepoRoot).Path } else { (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..")).Path }
$outOps = Join-Path $repoRoot "out\ops"
$serve = Join-Path $repoRoot "ops\serve.ps1"

Write-Host "🧪 Smoke Test: Vo3lk3r Ops Server" -ForegroundColor Cyan
Write-Host "  RepoRoot: $repoRoot"
Write-Host "  Port: $Port"
Write-Host "  TimeoutSec: $TimeoutSec"
Write-Host ""

# 1. Check serve.ps1 exists
if (-not (Test-Path -LiteralPath $serve)) {
  Write-Error "❌ serve.ps1 not found: $serve"
  exit 1
}
Write-Host "✅ serve.ps1 found"

# 2. Start serve.ps1 in background with timeout
Write-Host "⏳ Starting server in background..." -ForegroundColor Yellow
$proc = Start-Process pwsh -ArgumentList @(
  '-NoProfile',
  '-ExecutionPolicy', 'Bypass',
  '-File', $serve,
  '-Port', $Port,
  '-RepoRoot', $repoRoot
) -PassThru -WindowStyle Hidden

if (-not $proc) {
  Write-Error "❌ Failed to start server process"
  exit 1
}
Write-Host "✅ Server process started (PID: $($proc.Id))"

# 3. Wait for server to bind and test connectivity
$stopwatch = [System.Diagnostics.Stopwatch]::StartNew()
$success = $false
$lastError = ""

try {
  while ($stopwatch.Elapsed.TotalSeconds -lt $TimeoutSec) {
    try {
      $response = Invoke-WebRequest -Uri "http://localhost:$Port/" -TimeoutSec 2 -ErrorAction SilentlyContinue
      if ($response.StatusCode -eq 200) {
        $success = $true
        Write-Host "✅ HTTP 200 OK received"
        Write-Host "✅ Content-Type: $($response.Headers['Content-Type'])"
        Write-Host "✅ Response length: $($response.Content.Length) bytes"
        break
      }
    }
    catch {
      $lastError = $_.Exception.Message
      Start-Sleep -Milliseconds 500
    }
  }
}
finally {
  $stopwatch.Stop()
}

# 4. Cleanup
Write-Host "🧹 Cleaning up..." -ForegroundColor Yellow
try {
  Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue | Out-Null
  Write-Host "✅ Process terminated"
}
catch {}

# 5. Report
Write-Host ""
if ($success) {
  Write-Host "✅ SMOKE TEST PASSED" -ForegroundColor Green
  exit 0
}
else {
  Write-Host "❌ SMOKE TEST FAILED" -ForegroundColor Red
  Write-Host "   Last error: $lastError"
  Write-Host "   Timeout after $([Math]::Round($stopwatch.Elapsed.TotalSeconds, 1))s"
  exit 1
}
