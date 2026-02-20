param(
  [string]$TaskName = "VO3LK3R Local System Autopilot",
  [int]$IntervalMinutes = 15,
  [switch]$DryRun
)

$ErrorActionPreference = "Stop"

if ($IntervalMinutes -lt 1) {
  Write-Host "Fehler: IntervalMinutes muss >= 1 sein."
  exit 2
}

$repoRoot = (Resolve-Path ".").Path
$runner = Join-Path $repoRoot "vo3lkr_local_system\scripts\run_autopilot.ps1"
if (-not (Test-Path $runner)) {
  Write-Host "Fehler: Runner-Skript nicht gefunden: $runner"
  exit 3
}

$runUser = "$env:USERDOMAIN\$env:USERNAME"
$tr = "powershell -NoProfile -ExecutionPolicy Bypass -File `"$runner`" -Once -SleepSeconds 1"

$args = @(
  "/Create",
  "/TN", $TaskName,
  "/SC", "MINUTE",
  "/MO", "$IntervalMinutes",
  "/TR", $tr,
  "/RU", $runUser,
  "/RL", "LIMITED",
  "/F"
)

if ($DryRun) {
  Write-Host "Dry-Run: Geplanter Befehl"
  Write-Host ("schtasks " + ($args -join " "))
  Write-Host "Nächste Schritte:"
  Write-Host "1) Ohne -DryRun ausführen, um den Task anzulegen."
  Write-Host "2) Mit 'schtasks /Query /TN ""$TaskName""' prüfen."
  exit 0
}

& schtasks @args | Out-Host
if ($LASTEXITCODE -ne 0) {
  Write-Host "Fehler: Task konnte nicht angelegt werden."
  exit 10
}

Write-Host "Task erfolgreich angelegt: $TaskName"
Write-Host "Nächste Schritte:"
Write-Host "1) Status prüfen: schtasks /Query /TN ""$TaskName"""
Write-Host "2) Bei Bedarf manuell starten: schtasks /Run /TN ""$TaskName"""
exit 0
