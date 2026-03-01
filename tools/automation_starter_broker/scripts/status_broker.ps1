param(
  [string]$Endpoint = "http://127.0.0.1:8787/health"
)

$ErrorActionPreference = "Stop"

$repoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..\..")
$pidFile = Join-Path $repoRoot "tools\automation_starter_broker\runtime\broker.pid"
$stderrLog = Join-Path $repoRoot "tools\automation_starter_broker\runtime\broker.stderr.log"
$listenerPid = $null

$brokerPid = $null
$pidRunning = $false
if (Test-Path -LiteralPath $pidFile) {
  $pidRaw = (Get-Content -LiteralPath $pidFile -ErrorAction SilentlyContinue | Select-Object -First 1).Trim()
  if ($pidRaw) {
    $brokerPid = [int]$pidRaw
    $pidRunning = [bool](Get-Process -Id $brokerPid -ErrorAction SilentlyContinue)
  }
}

if (-not $pidRunning -and (Test-Path -LiteralPath $stderrLog)) {
  $line = Get-Content -LiteralPath $stderrLog | Select-Object -Last 80 | Where-Object { $_ -match 'Started server process \[(\d+)\]' } | Select-Object -Last 1
  if ($line -and $line -match 'Started server process \[(\d+)\]') {
    $candidate = [int]$Matches[1]
    if (Get-Process -Id $candidate -ErrorAction SilentlyContinue) {
      $brokerPid = $candidate
      $pidRunning = $true
      Set-Content -LiteralPath $pidFile -Value "$brokerPid" -Encoding ascii
    }
  }
}

$healthOk = $false
$healthPayload = $null
try {
  $resp = Invoke-RestMethod -Uri $Endpoint -Method Get -TimeoutSec 4
  $healthPayload = $resp
  if ($null -ne $resp.ok) {
    $healthOk = [bool]$resp.ok
  }
}
catch {
  $healthOk = $false
}

if ($healthOk -and -not $pidRunning) {
  try {
    $uri = [Uri]$Endpoint
    $port = [int]$uri.Port

    try {
      $conn = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction Stop | Select-Object -First 1
      if ($conn -and $conn.OwningProcess) {
        $candidate = [int]$conn.OwningProcess
        if (Get-Process -Id $candidate -ErrorAction SilentlyContinue) {
          $listenerPid = $candidate
        }
      }
    }
    catch {
      $netstatLines = netstat -ano | Select-String -Pattern (":{0}\s+.*LISTENING\s+(\d+)$" -f $port)
      if ($netstatLines) {
        $m = [regex]::Match($netstatLines[0].ToString(), "LISTENING\s+(\d+)$")
        if ($m.Success) {
          $candidate = [int]$m.Groups[1].Value
          if (Get-Process -Id $candidate -ErrorAction SilentlyContinue) {
            $listenerPid = $candidate
          }
        }
      }
    }

    if ($listenerPid) {
      $brokerPid = $listenerPid
      $pidRunning = $true
      Set-Content -LiteralPath $pidFile -Value "$brokerPid" -Encoding ascii
    }
  }
  catch {
    # Best-effort reconciliation only.
  }
}

$result = [pscustomobject]@{
  pid_file_exists = (Test-Path -LiteralPath $pidFile)
  pid = $brokerPid
  pid_running = $pidRunning
  listener_pid = $listenerPid
  endpoint = $Endpoint
  health_ok = $healthOk
  observed_live = $healthOk
  managed_live = ($pidRunning -and $healthOk)
  consistent = ((-not $healthOk) -or $pidRunning)
  health_payload = $healthPayload
}

$result | ConvertTo-Json -Depth 6
