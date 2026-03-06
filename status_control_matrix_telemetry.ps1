[CmdletBinding()]
param(
  [string]$BindHost = "127.0.0.1",
  [int]$Port = 8788
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

function Resolve-ListeningPid {
  param([int]$CandidatePort)
  if ($CandidatePort -le 0) { return $null }
  try {
    $conn = Get-NetTCPConnection -LocalAddress $BindHost -LocalPort $CandidatePort -State Listen -ErrorAction Stop |
      Select-Object -First 1
    if ($conn -and $conn.OwningProcess -gt 0) {
      return [int]$conn.OwningProcess
    }
  } catch {
  }
  try {
    $line = netstat -ano -p tcp |
      Select-String -Pattern ("{0}:{1}\s+LISTENING\s+(\d+)\s*$" -f [regex]::Escape($BindHost), $CandidatePort) |
      Select-Object -First 1
    if ($line -and $line.Matches.Count -gt 0) {
      return [int]$line.Matches[0].Groups[1].Value
    }
  } catch {
  }
  return $null
}

function Test-MatrixEndpoint {
  param([string]$Uri)
  try {
    $resp = Invoke-WebRequest -Uri $Uri -TimeoutSec 2 -UseBasicParsing
    return ($resp.StatusCode -eq 200)
  } catch {
    return $false
  }
}

$RepoRoot = if ($PSScriptRoot) { $PSScriptRoot } else { (Get-Location).Path }
$StateRoot = Join-Path $RepoRoot "01_CORE\control_matrix\monitoring"
$PidFile = Join-Path $StateRoot "telemetry_server.pid"
$StdoutLog = Join-Path $StateRoot "telemetry_server.log"
$StderrLog = Join-Path $StateRoot "telemetry_server.err.log"
$endpoint = "http://$BindHost`:$Port/api/system/observability"

$pidFromFile = $null
if (Test-Path -LiteralPath $PidFile -PathType Leaf) {
  $rawPid = (Get-Content -LiteralPath $PidFile -Raw).Trim()
  if ($rawPid -match '^\d+$') {
    $pidFromFile = [int]$rawPid
  }
}

$listeningPid = Resolve-ListeningPid -CandidatePort $Port
$effectivePid = if ($listeningPid) { $listeningPid } else { $pidFromFile }
$processRunning = $false
if ($effectivePid) {
  $processRunning = [bool](Get-Process -Id $effectivePid -ErrorAction SilentlyContinue)
}
$endpointReachable = Test-MatrixEndpoint -Uri $endpoint

[pscustomobject]@{
  status = if ($endpointReachable) { "ok" } elseif ($processRunning -or $pidFromFile -or $listeningPid) { "warn" } else { "down" }
  host = $BindHost
  port = $Port
  endpoint = $endpoint
  endpoint_reachable = $endpointReachable
  pid_file = $PidFile
  pid_from_file = $pidFromFile
  listening_pid = $listeningPid
  effective_pid = $effectivePid
  process_running = $processRunning
  stdout_log = $StdoutLog
  stderr_log = $StderrLog
} | ConvertTo-Json -Depth 6

if ($endpointReachable) { exit 0 }
if ($processRunning -or $pidFromFile -or $listeningPid) { exit 1 }
exit 2
