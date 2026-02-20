param(
  [string]$TaskName = "VO3LK3R Local System Daily Health Report",
  [string]$Time = "08:00",
  [switch]$DryRun
)

$ErrorActionPreference = "Stop"
$repoRoot = (Resolve-Path ".").Path
$script = Join-Path $repoRoot "vo3lkr_local_system\scripts\run_daily_health_report.ps1"
if (-not (Test-Path $script)) {
  Write-Host "Fehler: Script nicht gefunden: $script"
  exit 3
}

$runUser = "$env:USERDOMAIN\$env:USERNAME"
$tr = "powershell -NoProfile -ExecutionPolicy Bypass -File `"$script`""
$args = @(
  "/Create",
  "/TN", $TaskName,
  "/SC", "DAILY",
  "/ST", $Time,
  "/TR", $tr,
  "/RU", $runUser,
  "/RL", "LIMITED",
  "/F"
)

if ($DryRun) {
  Write-Host "Dry-Run: Geplanter Befehl"
  Write-Host ("schtasks " + ($args -join " "))
  Write-Host "Nächste Schritte:"
  Write-Host "1) Ohne -DryRun ausführen."
  Write-Host "2) Danach Task per schtasks /Query prüfen."
  exit 0
}

& schtasks @args | Out-Host
if ($LASTEXITCODE -ne 0) {
  Write-Host "Fehler: Daily Health Task konnte nicht angelegt werden."
  exit 10
}

Write-Host "Task erfolgreich angelegt: $TaskName"
Write-Host "Nächste Schritte:"
Write-Host "1) Manuell starten: schtasks /Run /TN ""$TaskName"""
Write-Host "2) Report prüfen unter vo3lkr_local_system/logs/audit/"
exit 0
