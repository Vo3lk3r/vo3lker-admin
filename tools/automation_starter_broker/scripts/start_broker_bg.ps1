param(
  [int]$Port = 8787
)

$ErrorActionPreference = "Stop"

$repoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..\..")
$brokerRoot = Join-Path $repoRoot "tools\automation_starter_broker"
$venvPython = Join-Path $repoRoot ".venv\Scripts\python.exe"
$pythonExe = if (Test-Path -LiteralPath $venvPython) { $venvPython } else { "python" }
$runtimeDir = Join-Path $repoRoot "tools\automation_starter_broker\runtime"
$pidFile = Join-Path $runtimeDir "broker.pid"
$stdoutLog = Join-Path $runtimeDir "broker.stdout.log"
$stderrLog = Join-Path $runtimeDir "broker.stderr.log"

New-Item -ItemType Directory -Path $runtimeDir -Force | Out-Null

if (Test-Path -LiteralPath $pidFile) {
  $existingPid = (Get-Content -LiteralPath $pidFile -ErrorAction SilentlyContinue | Select-Object -First 1).Trim()
  if ($existingPid) {
    $proc = Get-Process -Id ([int]$existingPid) -ErrorAction SilentlyContinue
    if ($proc) {
      Write-Host "Broker already running (PID=$existingPid)."
      exit 0
    }
  }
}

$args = @(
  '-m', 'uvicorn',
  'broker.app:app',
  '--host', '127.0.0.1',
  '--port', "$Port",
  '--log-level', 'info'
)

$proc = Start-Process `
  -FilePath $pythonExe `
  -ArgumentList $args `
  -PassThru `
  -WorkingDirectory $brokerRoot `
  -RedirectStandardOutput $stdoutLog `
  -RedirectStandardError $stderrLog `
  -WindowStyle Hidden

Start-Sleep -Milliseconds 800
if ($proc.HasExited) {
  $err = ""
  if (Test-Path -LiteralPath $stderrLog) {
    $err = (Get-Content -LiteralPath $stderrLog | Select-Object -Last 20) -join "`n"
  }
  throw "Broker process exited immediately. stderr: $err"
}

$brokerPid = $proc.Id
if (Test-Path -LiteralPath $stderrLog) {
  $line = Get-Content -LiteralPath $stderrLog | Select-Object -Last 40 | Where-Object { $_ -match 'Started server process \[(\d+)\]' } | Select-Object -Last 1
  if ($line -and $line -match 'Started server process \[(\d+)\]') {
    $parsed = [int]$Matches[1]
    if (Get-Process -Id $parsed -ErrorAction SilentlyContinue) {
      $brokerPid = $parsed
    }
  }
}

Set-Content -LiteralPath $pidFile -Value "$brokerPid" -Encoding ascii

Write-Host "Broker started in background (PID=$brokerPid, Port=$Port)."
