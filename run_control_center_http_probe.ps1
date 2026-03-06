[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$workspace = $PSScriptRoot
$logsDir = Join-Path $workspace "01_CORE\monitoring\logs"
$portFile = Join-Path $logsDir "port.txt"
if (-not (Test-Path -LiteralPath $portFile -PathType Leaf)) {
  throw "Port-Datei fehlt: $portFile"
}

$portRaw = (Get-Content -LiteralPath $portFile -Raw).Trim()
if ($portRaw -notmatch '^\d+$') {
  throw "Ungueltiger Port in $portFile"
}

$port = [int]$portRaw
$targets = @(
  "/api/status",
  "/dashboard.html",
  "/api/dashboard",
  "/api/control-center"
)

$results = foreach ($path in $targets) {
  $uri = "http://127.0.0.1:$port$path"
  try {
    $resp = Invoke-WebRequest -Uri $uri -TimeoutSec 5
    [pscustomobject]@{
      path = $path
      status_code = [int]$resp.StatusCode
      ok = ($resp.StatusCode -eq 200)
    }
  } catch {
    [pscustomobject]@{
      path = $path
      status_code = 0
      ok = $false
    }
  }
}

$overall = if (@($results | Where-Object { -not $_.ok }).Count -gt 0) { "warn" } else { "ok" }
[pscustomobject]@{
  workspace = $workspace
  port = $port
  overall_status = $overall
  checks = $results
} | ConvertTo-Json -Depth 10

if ($overall -eq "warn") { exit 1 }
exit 0
