[CmdletBinding()]
param(
  [string]$BindHost = "127.0.0.1",
  [int]$Port = 8788,
  [switch]$Foreground
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

function Test-MatrixEndpoint {
  param(
    [string]$Uri,
    [int]$Attempts = 10,
    [int]$DelayMilliseconds = 500
  )

  for ($i = 0; $i -lt $Attempts; $i++) {
    try {
      $resp = Invoke-WebRequest -Uri $Uri -TimeoutSec 2 -UseBasicParsing
      if ($resp.StatusCode -eq 200) {
        return $true
      }
    } catch {
    }
    Start-Sleep -Milliseconds $DelayMilliseconds
  }
  return $false
}

function Resolve-UvicornPidFromLog {
  param([string]$Path)
  if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
    return $null
  }
  try {
    $match = Get-Content -LiteralPath $Path |
      Select-String -Pattern 'Started server process \[(\d+)\]' |
      Select-Object -Last 1
    if ($match -and $match.Matches.Count -gt 0) {
      return [int]$match.Matches[0].Groups[1].Value
    }
  } catch {
  }
  return $null
}

$RepoRoot = if ($PSScriptRoot) { $PSScriptRoot } else { (Get-Location).Path }
$RuntimeScript = Join-Path $RepoRoot "01_CORE\monitoring\scripts\control_center_runtime.ps1"
$ServerScript = Join-Path $RepoRoot "01_CORE\control_matrix\telemetry_server.py"
$StateRoot = Join-Path $RepoRoot "01_CORE\control_matrix\monitoring"
$StdoutLog = Join-Path $StateRoot "telemetry_server.log"
$StderrLog = Join-Path $StateRoot "telemetry_server.err.log"
$PidFile = Join-Path $StateRoot "telemetry_server.pid"

if (-not (Test-Path -LiteralPath $RuntimeScript -PathType Leaf)) {
  throw "Control-Center-Runtime-Skript fehlt: $RuntimeScript"
}
if (-not (Test-Path -LiteralPath $ServerScript -PathType Leaf)) {
  throw "Control-Matrix-Telemetry-Server fehlt: $ServerScript"
}

. $RuntimeScript

$runtime = Resolve-ControlCenterRuntime
$launcher = $runtime.Launcher
$probe = Test-ControlCenterDependencyStack -Launcher $launcher
if (-not $probe.Healthy) {
  throw "Control-Center-Runtime ist nicht bereit: $($probe.Reason)"
}

New-Item -ItemType Directory -Force -Path $StateRoot | Out-Null

$serverArgs = @("-u", $ServerScript, "--host", $BindHost, "--port", [string]$Port)
$argumentString = ($serverArgs | ForEach-Object {
  if ($_ -match '\s') { '"' + $_ + '"' } else { $_ }
}) -join ' '

if ($Foreground) {
  $envMap = @{}
  foreach ($key in $launcher.Environment.Keys) {
    $envMap[$key] = $launcher.Environment[$key]
  }
  $envMap["VO3LKR_ROOT"] = $RepoRoot
  Write-Output ("Starting Control Matrix telemetry on http://{0}:{1}/api/system/observability" -f $BindHost, $Port)
  $result = Invoke-ControlCenterPython -Exe $launcher.Exe -Arguments $serverArgs -Environment $envMap
  if (($null -ne $result.ExitCode) -and ($result.ExitCode -ne 0)) {
    throw "Control-Matrix-Telemetry-Server fehlgeschlagen. $($result.Output)"
  }
} else {
  Set-Content -LiteralPath $StdoutLog -Value $null -Encoding UTF8
  Set-Content -LiteralPath $StderrLog -Value $null -Encoding UTF8

  $cmdSegments = New-Object System.Collections.Generic.List[string]
  foreach ($key in $launcher.Environment.Keys) {
    $cmdSegments.Add(('set "{0}={1}"' -f $key, [string]$launcher.Environment[$key])) | Out-Null
  }
  $cmdSegments.Add(('set "VO3LKR_ROOT={0}"' -f $RepoRoot)) | Out-Null
  $cmdSegments.Add(('"{0}" {1} 1>>"{2}" 2>>"{3}"' -f $launcher.Exe, $argumentString, $StdoutLog, $StderrLog)) | Out-Null
  $cmdCommand = ($cmdSegments -join " && ")

  $proc = Start-Process -FilePath "cmd.exe" -ArgumentList @("/d", "/c", $cmdCommand) -WorkingDirectory $RepoRoot -WindowStyle Hidden -PassThru
  Start-Sleep -Seconds 2
  $proc.Refresh()
  if ($proc.HasExited) {
    $stdout = if (Test-Path -LiteralPath $StdoutLog) { (Get-Content -LiteralPath $StdoutLog -Raw).Trim() } else { "" }
    $stderr = if (Test-Path -LiteralPath $StderrLog) { (Get-Content -LiteralPath $StderrLog -Raw).Trim() } else { "" }
    if (Test-Path -LiteralPath $PidFile) {
      Remove-Item -LiteralPath $PidFile -Force -ErrorAction SilentlyContinue
    }
    $detail = @($stderr, $stdout) | Where-Object { $_ } | Select-Object -First 1
    throw "Control-Matrix-Telemetry-Server ist direkt beendet worden. $detail"
  }

  $observabilityUrl = "http://$BindHost`:$Port/api/system/observability"
  if (-not (Test-MatrixEndpoint -Uri $observabilityUrl)) {
    $proc.Refresh()
    if (-not $proc.HasExited) {
      Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
    }
    if (Test-Path -LiteralPath $PidFile) {
      Remove-Item -LiteralPath $PidFile -Force -ErrorAction SilentlyContinue
    }
    $stdout = if (Test-Path -LiteralPath $StdoutLog) { (Get-Content -LiteralPath $StdoutLog -Raw).Trim() } else { "" }
    $stderr = if (Test-Path -LiteralPath $StderrLog) { (Get-Content -LiteralPath $StderrLog -Raw).Trim() } else { "" }
    $detail = @($stderr, $stdout) | Where-Object { $_ } | Select-Object -First 1
    throw "Control-Matrix-Telemetry-Server wurde gestartet, aber der Endpunkt blieb nicht erreichbar. $detail"
  }

  $serverPid = Resolve-UvicornPidFromLog -Path $StderrLog
  if ($null -eq $serverPid) {
    $serverPid = $proc.Id
  }
  Set-Content -LiteralPath $PidFile -Value $serverPid -Encoding UTF8

  [pscustomobject]@{
    status = "ok"
    host = $BindHost
    port = $Port
    pid = $serverPid
    observability_url = $observabilityUrl
    system_status_url = "http://$BindHost`:$Port/api/system/status"
    pid_file = $PidFile
    stdout_log = $StdoutLog
    stderr_log = $StderrLog
  } | ConvertTo-Json -Depth 6
  exit 0
}
