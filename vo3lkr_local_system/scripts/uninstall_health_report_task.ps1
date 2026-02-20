param(
  [string]$TaskName = "VO3LK3R Local System Daily Health Report",
  [switch]$DryRun
)

$ErrorActionPreference = "Stop"

if ($DryRun) {
  Write-Host "Dry-Run: Geplanter Befehl"
  Write-Host ("schtasks /Delete /TN `"" + $TaskName + "`" /F")
  Write-Host "Nächste Schritte:"
  Write-Host "1) Ohne -DryRun ausführen, um den Task zu entfernen."
  exit 0
}

& schtasks /Query /TN $TaskName > $null 2>&1
if ($LASTEXITCODE -ne 0) {
  Write-Host "Hinweis: Task nicht gefunden: $TaskName"
  exit 0
}

& schtasks /Delete /TN $TaskName /F | Out-Host
if ($LASTEXITCODE -ne 0) {
  Write-Host "Fehler: Task konnte nicht entfernt werden."
  exit 10
}

Write-Host "Task entfernt: $TaskName"
Write-Host "Nächste Schritte:"
Write-Host "1) Optional neu installieren mit install_health_report_task.ps1"
exit 0
