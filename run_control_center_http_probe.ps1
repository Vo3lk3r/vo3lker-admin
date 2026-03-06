[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$workspace = $PSScriptRoot
$logsDir = Join-Path $workspace "01_CORE\monitoring\logs"
$portFile = Join-Path $logsDir "port.txt"
$serverErrLog = Join-Path $logsDir "server.err.log"
$runtimeLog = Join-Path $logsDir "control_center_runtime.log"
$dataRoot = Join-Path $workspace "01_CORE\dev_agent\data"
$latestPath = Join-Path $dataRoot "control_center_probe_latest.json"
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

function Get-RecentLogTail {
  param(
    [string]$Path,
    [int]$Lines = 30
  )

  if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
    return @()
  }
  try {
    return @(Get-Content -LiteralPath $Path -Tail $Lines -ErrorAction Stop)
  } catch {
    return @()
  }
}

function Get-LogLines {
  param([string]$Path)

  if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
    return @()
  }
  try {
    return @(Get-Content -LiteralPath $Path -ErrorAction Stop)
  } catch {
    return @()
  }
}

function Get-DependencyMismatchDetail {
  param([string[]]$Lines)

  foreach ($line in @($Lines)) {
    if ($line -match "installed pydantic-core version \(([^)]+)\) is incompatible .* requires ([0-9.]+)") {
      return [pscustomobject]@{
        detected = $true
        type = "pydantic_core_mismatch"
        installed = $matches[1]
        required = $matches[2]
      }
    }
  }

  return $null
}

function Write-JsonFile {
  param([string]$Path, $Payload, [int]$Depth = 20)
  $parent = Split-Path -Parent $Path
  if (-not (Test-Path -LiteralPath $parent)) {
    New-Item -ItemType Directory -Force -Path $parent | Out-Null
  }
  $Payload | ConvertTo-Json -Depth $Depth | Set-Content -LiteralPath $Path -Encoding UTF8
}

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

$allHttpOk = @($results | Where-Object { -not $_.ok }).Count -eq 0
$runtimeTail = Get-RecentLogTail -Path $runtimeLog
$serverErrTail = Get-RecentLogTail -Path $serverErrLog -Lines 120
$serverErrAll = Get-LogLines -Path $serverErrLog
$dependencyMismatch = Get-DependencyMismatchDetail -Lines $serverErrAll
$fallbackReason = $null
$fallbackStatus = "warn"

if (-not $allHttpOk) {
  if ($dependencyMismatch) {
    $fallbackReason = "runtime_dependency_mismatch"
    $fallbackStatus = "warn"
  } elseif (@($runtimeTail | Where-Object { $_ -match "app_startup" }).Count -gt 0) {
    $fallbackReason = "runtime_started_but_http_unreachable"
    $fallbackStatus = "warn"
  }
}

$overall = if ($allHttpOk) { "ok" } else { $fallbackStatus }
$payload = [pscustomobject]@{
  updated_at_utc = (Get-Date).ToUniversalTime().ToString("o")
  workspace = $workspace
  port = $port
  overall_status = $overall
  summary = [pscustomobject]@{
    total = @($results).Count
    ok = @($results | Where-Object { $_.ok }).Count
    failed = @($results | Where-Object { -not $_.ok }).Count
    failed_paths = @($results | Where-Object { -not $_.ok } | ForEach-Object { $_.path })
  }
  checks = $results
  fallback = [pscustomobject]@{
    reason = $fallbackReason
    runtime_log_seen = (@($runtimeTail).Count -gt 0)
    server_err_seen = (@($serverErrTail).Count -gt 0)
    dependency_mismatch = $dependencyMismatch
    runtime_tail = $runtimeTail
    server_err_tail = $serverErrTail
  }
}

Write-JsonFile -Path $latestPath -Payload $payload -Depth 10
$payload | ConvertTo-Json -Depth 10

if ($overall -eq "warn") { exit 1 }
exit 0
