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

function Wait-EndpointDown {
  param(
    [string]$Uri,
    [int]$Attempts = 10,
    [int]$DelayMilliseconds = 500
  )
  for ($i = 0; $i -lt $Attempts; $i++) {
    if (-not (Test-MatrixEndpoint -Uri $Uri)) {
      return $true
    }
    Start-Sleep -Milliseconds $DelayMilliseconds
  }
  return $false
}

$RepoRoot = if ($PSScriptRoot) { $PSScriptRoot } else { (Get-Location).Path }
$StateRoot = Join-Path $RepoRoot "01_CORE\control_matrix\monitoring"
$PidFile = Join-Path $StateRoot "telemetry_server.pid"
$endpoint = "http://$BindHost`:$Port/api/system/observability"

$pidFromFile = $null
if (Test-Path -LiteralPath $PidFile -PathType Leaf) {
  $rawPid = (Get-Content -LiteralPath $PidFile -Raw).Trim()
  if ($rawPid -match '^\d+$') {
    $pidFromFile = [int]$rawPid
  }
}

$listeningPid = Resolve-ListeningPid -CandidatePort $Port
$targetPid = if ($listeningPid) { $listeningPid } else { $pidFromFile }
$stopAction = "no_process"
$stopped = $false

if ($targetPid) {
  $proc = Get-Process -Id $targetPid -ErrorAction SilentlyContinue
  if ($proc) {
    Stop-Process -Id $targetPid -Force -ErrorAction SilentlyContinue
    $stopAction = "stop_process"
    $stopped = Wait-EndpointDown -Uri $endpoint
  } else {
    $stopAction = "process_missing"
    $stopped = -not (Test-MatrixEndpoint -Uri $endpoint)
  }
} else {
  $stopped = -not (Test-MatrixEndpoint -Uri $endpoint)
}

if ($stopped -and (Test-Path -LiteralPath $PidFile -PathType Leaf)) {
  Remove-Item -LiteralPath $PidFile -Force -ErrorAction SilentlyContinue
}

[pscustomobject]@{
  status = if ($stopped) { "stopped" } else { "warn" }
  host = $BindHost
  port = $Port
  endpoint = $endpoint
  stop_action = $stopAction
  pid_from_file = $pidFromFile
  listening_pid = $listeningPid
  target_pid = $targetPid
  endpoint_reachable = (Test-MatrixEndpoint -Uri $endpoint)
  pid_file_removed = -not (Test-Path -LiteralPath $PidFile -PathType Leaf)
} | ConvertTo-Json -Depth 6

if ($stopped) { exit 0 }
exit 1
