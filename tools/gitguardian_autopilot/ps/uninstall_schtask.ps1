$ErrorActionPreference = "Stop"

$taskName = "Vo3lk3r GitGuardian Autopilot"
try {
  if (Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue) {
    Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -ErrorAction Stop
    if (Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue) {
      Write-Host "Fehler: Task konnte nicht entfernt werden: $taskName"
      exit 1
    }
    Write-Host "Task entfernt: $taskName"
  } else {
    Write-Host "Task nicht vorhanden: $taskName"
  }
}
catch {
  Write-Host "Fehler beim Entfernen des Tasks: $($_.Exception.Message)"
  exit 1
}

Write-Host "Nächste Schritte: 1) Bei Bedarf erneut mit install_schtask.ps1 installieren."
