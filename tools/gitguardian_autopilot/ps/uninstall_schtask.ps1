$ErrorActionPreference = "Stop"

$taskName = "Vo3lk3r GitGuardian Autopilot"
if (Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue) {
  Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
  Write-Host "Task entfernt: $taskName"
} else {
  Write-Host "Task nicht vorhanden: $taskName"
}
Write-Host "Nächste Schritte: 1) Bei Bedarf erneut mit install_schtask.ps1 installieren."
