param(
  [switch]$RunWithHighestPrivileges
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$scriptPath = Join-Path $root "run_dev_agent.cmd"
if (-not (Test-Path -LiteralPath $scriptPath -PathType Leaf)) {
  throw "Missing script: $scriptPath"
}

$userId = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$runLevel = if ($RunWithHighestPrivileges) { "Highest" } else { "Limited" }
$action = New-ScheduledTaskAction -Execute "cmd.exe" -Argument "/c `"$scriptPath`"" -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -Daily -At "08:30"
$principal = New-ScheduledTaskPrincipal -UserId $userId -LogonType Interactive -RunLevel $runLevel
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries

Register-ScheduledTask `
  -TaskName "VO3LK3R-Dev-Agent-Daily" `
  -Action $action `
  -Trigger $trigger `
  -Principal $principal `
  -Settings $settings `
  -Force | Out-Null

Write-Host "VO3LK3R-Dev-Agent-Daily installiert."
