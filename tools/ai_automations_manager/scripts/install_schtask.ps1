param(
  [string]$TaskName = "Vo3lk3r AI Automations Manager (Pilot)",
  [int]$EveryMinutes = 5,
  [switch]$EnableActiveRun
)

$ErrorActionPreference = "Stop"

if ($EveryMinutes -lt 1) {
  throw "EveryMinutes must be >= 1"
}

$managerRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$wrapper = Join-Path $managerRoot "scripts\run_manager.ps1"
$configPath = Join-Path $managerRoot "config\automations.yaml"

if (-not (Test-Path -LiteralPath $wrapper)) {
  throw "Wrapper not found: $wrapper"
}
if (-not (Test-Path -LiteralPath $configPath)) {
  throw "Config not found: $configPath"
}

$existing = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if ($existing) {
  Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction Stop
}

$actionArgs = "-NoProfile -ExecutionPolicy Bypass -File `"$wrapper`" -ConfigPath `"$configPath`""
if (-not $EnableActiveRun) {
  $actionArgs += " -AutopilotOff"
}
$action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument $actionArgs -WorkingDirectory $managerRoot
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) `
  -RepetitionInterval (New-TimeSpan -Minutes $EveryMinutes) `
  -RepetitionDuration (New-TimeSpan -Days 3650)

$userId = if ($env:USERDOMAIN) { "$($env:USERDOMAIN)\$($env:USERNAME)" } else { $env:USERNAME }
$principal = New-ScheduledTaskPrincipal -UserId $userId -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Force | Out-Null
if (-not (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue)) {
  throw "Task registration could not be verified: $TaskName"
}

Write-Host "Task installed: $TaskName"
Write-Host "Interval: every $EveryMinutes minute(s)"
if ($EnableActiveRun) {
  Write-Host "Mode: ACTIVE (manager jobs are allowed to run)." -ForegroundColor Yellow
}
else {
  Write-Host "Mode: SAFE (AUTOPILOT_OFF=1 enforced by task wrapper)." -ForegroundColor Green
}
