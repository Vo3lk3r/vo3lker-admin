param(
  [string]$TaskName = "Vo3lk3r Automation Starter Broker",
  [int]$Port = 8787
)

$ErrorActionPreference = "Stop"

$repoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..\..")
$startScript = Join-Path $repoRoot "tools\automation_starter_broker\scripts\start_broker.ps1"

if (-not (Test-Path -LiteralPath $startScript)) {
  throw "Start script not found: $startScript"
}

$args = "-NoProfile -ExecutionPolicy Bypass -File `"$startScript`" -Port $Port"

$existing = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if ($existing) {
  Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false | Out-Null
}

$registered = $false
try {
  $action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument $args -WorkingDirectory $repoRoot
  $trigger = New-ScheduledTaskTrigger -AtLogOn
  $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

  Register-ScheduledTask `
    -TaskName $TaskName `
    -Action $action `
    -Trigger $trigger `
    -Settings $settings `
    -Description "Startet den lokalen Vo3lk3r Automation Starter Broker bei Login." `
    -Force | Out-Null
  $registered = $true
}
catch {
  # Fallback for environments where Register-ScheduledTask is blocked.
  & schtasks /Create /TN $TaskName /SC ONLOGON /TR "powershell.exe $args" /RL LIMITED /F | Out-Null
  if ($LASTEXITCODE -eq 0) {
    $registered = $true
  }
}

if (-not $registered) {
  throw "Failed to install task '$TaskName'."
}

Write-Host "Task installed: $TaskName"
Write-Host "Trigger: AtLogOn"
Write-Host "Port: $Port"
