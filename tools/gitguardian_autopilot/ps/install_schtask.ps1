$ErrorActionPreference = "Stop"

$taskName = "Vo3lk3r GitGuardian Autopilot"
$repoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..\..")
$wrapper = Join-Path $repoRoot "tools\gitguardian_autopilot\ps\gitguardian.ps1"

if (-not (Test-Path $wrapper)) {
  Write-Host "Fehler: Wrapper nicht gefunden: $wrapper"
  exit 1
}

$existing = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
if ($existing) {
  Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -ErrorAction Stop
}

$action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$wrapper`" -Command run-once"
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) `
  -RepetitionInterval (New-TimeSpan -Minutes 15) `
  -RepetitionDuration (New-TimeSpan -Days 3650)
$userId = if ($env:USERDOMAIN) { "$($env:USERDOMAIN)\$($env:USERNAME)" } else { $env:USERNAME }
$principal = New-ScheduledTaskPrincipal -UserId $userId -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Force | Out-Null
if (-not (Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue)) {
  Write-Host "Fehler: Task konnte nicht verifiziert werden: $taskName"
  exit 1
}

Write-Host "Task installiert: $taskName"
Write-Host "Nächste Schritte: 1) config.yml prüfen. 2) Bei Bedarf autopilot_on auf true setzen."
