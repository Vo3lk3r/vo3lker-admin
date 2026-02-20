param(
  [switch]$Once,
  [int]$Cycles = 0,
  [int]$SleepSeconds = 10,
  [switch]$ShowHealthOnly
)

$ErrorActionPreference = "Stop"
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
Set-Location $repoRoot

function Get-PythonExe {
  $venvPy = Join-Path $repoRoot ".venv\Scripts\python.exe"
  if (Test-Path $venvPy) {
    return $venvPy
  }
  return "python"
}

function Read-JsonOrNull {
  param([string]$Path)
  if (-not (Test-Path $Path)) {
    return $null
  }
  try {
    return Get-Content $Path -Raw | ConvertFrom-Json
  }
  catch {
    return $null
  }
}

function Show-Health {
  $rhPath = Join-Path $repoRoot "vo3lkr_local_system\logs\audit\repo_health_last.json"
  $obsPath = Join-Path $repoRoot "vo3lkr_local_system\logs\metrics\observability_snapshot.json"
  $rh = Read-JsonOrNull -Path $rhPath
  $obs = Read-JsonOrNull -Path $obsPath

  Write-Host "=== VO3LK3R Autopilot Health ==="
  if ($null -eq $rh) {
    Write-Host "- repo_health: nicht vorhanden"
  }
  else {
    Write-Host ("- repo_health: ok={0}, blockers={1}, secret_findings={2}, manual_gate={3}" -f $rh.ok, $rh.blockers, $rh.secret_findings, $rh.requires_manual_gate)
  }

  if ($null -eq $obs) {
    Write-Host "- observability: nicht vorhanden"
  }
  else {
    Write-Host ("- observability: heartbeat.cycle={0}, enabled_jobs={1}" -f $obs.heartbeat.cycle, ($obs.heartbeat.enabled_jobs -join ","))
    Write-Host ("- observability.repo_health: ok={0}, blockers={1}, secret_findings={2}, manual_gate={3}" -f $obs.repo_health.ok, $obs.repo_health.blockers, $obs.repo_health.secret_findings, $obs.repo_health.requires_manual_gate)
  }

  return @{
    repo_health = $rh
    observability = $obs
  }
}

$health = Show-Health
if ($ShowHealthOnly) {
  Write-Host "Nächste Schritte:"
  Write-Host "1) Bei fehlenden Daten Scheduler mit --once starten."
  Write-Host "2) Danach Health erneut prüfen."
  exit 0
}

$pythonExe = Get-PythonExe
Write-Host "VO3LK3R Autopilot Start (lokal)"
Write-Host ("Python: {0}" -f $pythonExe)

$args = @("-m", "vo3lkr_local_system.src.jobs.scheduler")
if ($Once) {
  $args += "--once"
}
if ($Cycles -gt 0) {
  $args += @("--cycles", "$Cycles")
}
if ($SleepSeconds -gt 0) {
  $args += @("--sleep-seconds", "$SleepSeconds")
}

& $pythonExe @args
$schedulerRc = $LASTEXITCODE
if ($schedulerRc -ne 0) {
  Write-Host ("Fehler: Scheduler beendet mit Exitcode {0}" -f $schedulerRc)
  Write-Host "Nächste Schritte:"
  Write-Host "1) logs/ prüfen (repo_health_last.json, observability_snapshot.json)."
  Write-Host "2) Scheduler mit --once erneut testen."
  exit 10
}

$health = Show-Health
$rh = $health.repo_health
if ($null -eq $rh) {
  Write-Host "Warnung: Kein repo_health-Output gefunden."
  exit 20
}

if ($rh.ok -eq $true -and [int]$rh.blockers -eq 0 -and [int]$rh.secret_findings -eq 0 -and $rh.requires_manual_gate -ne $true) {
  Write-Host "Autopilot-Lauf erfolgreich und gesund."
  Write-Host "Nächste Schritte:"
  Write-Host "1) Für Dauerbetrieb ohne --once starten oder Task Scheduler nutzen."
  Write-Host "2) Regelmäßig out/_MANUAL_REVIEW prüfen."
  exit 0
}

Write-Host "Autopilot-Lauf erfolgreich, aber mit manuellem Prüfbedarf."
Write-Host "Nächste Schritte:"
Write-Host "1) out/_MANUAL_REVIEW prüfen und Freigaben setzen."
Write-Host "2) repo_health_last.json auf Blocker/Findings prüfen."
exit 30
