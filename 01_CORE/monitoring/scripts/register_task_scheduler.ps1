param(
  [switch]$Unregister
)

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$MonitoringRoot = Split-Path -Parent $ScriptDir
$LogsDir = Join-Path $MonitoringRoot "logs"
$TaskLog = Join-Path $LogsDir "task_scheduler.log"
$EnsureScript = Join-Path $MonitoringRoot "scripts\ensure_dashboard.ps1"
$TaskName = "Vo3lk3rDashboard"

New-Item -ItemType Directory -Force -Path $LogsDir | Out-Null
if (-not (Test-Path $TaskLog)) { New-Item -ItemType File -Path $TaskLog | Out-Null }

function Write-TaskLog {
  param([string]$Message)
  Add-Content -Path $TaskLog -Value "$(Get-Date -Format o) $Message"
}

if ($Unregister) {
  try {
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction Stop
    Write-TaskLog "task_unregistered name=$TaskName"
    "Task entfernt: $TaskName"
    exit 0
  } catch {
    try {
      schtasks.exe /Delete /TN $TaskName /F | Out-Null
      if ($LASTEXITCODE -eq 0) {
        Write-TaskLog "task_unregistered_fallback name=$TaskName"
        "Task entfernt (Fallback): $TaskName"
      } else {
        Write-TaskLog "task_unregistered_info name=$TaskName message=not_found_or_blocked"
        Write-Warning "Task konnte nicht entfernt werden oder existiert nicht."
      }
      exit 0
    } catch {
      Write-TaskLog "task_unregistered_info name=$TaskName message=blocked"
      Write-Warning "Task konnte nicht entfernt werden oder existiert nicht."
      exit 0
    }
  }
}

if (-not (Test-Path $EnsureScript)) {
  throw "Self-Heal-Skript fehlt: $EnsureScript"
}

try {
  $action = New-ScheduledTaskAction -Execute "pwsh.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$EnsureScript`""
  $trigger = New-ScheduledTaskTrigger -AtLogOn
  $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -MultipleInstances IgnoreNew
  $principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited

  Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Force | Out-Null
  Write-TaskLog "task_registered name=$TaskName mode=at_logon"
  "Task registriert: $TaskName"
  exit 0
} catch {
  try {
    $taskCmd = "pwsh.exe -NoProfile -ExecutionPolicy Bypass -File `"$EnsureScript`""
    schtasks.exe /Create /F /SC ONLOGON /TN $TaskName /TR $taskCmd | Out-Null
    if ($LASTEXITCODE -eq 0) {
      Write-TaskLog "task_registered_fallback name=$TaskName mode=onlogon"
      "Task registriert (Fallback): $TaskName"
      exit 0
    }

    Write-TaskLog "task_register_info name=$TaskName message=access_denied_or_blocked"
    Write-Warning "Task Registrierung blockiert (z. B. Zugriff verweigert). Optional als Administrator ausfuehren."
    exit 0
  } catch {
    Write-TaskLog "task_register_info name=$TaskName message=blocked"
    Write-Warning "Task Registrierung blockiert (z. B. Zugriff verweigert). Optional als Administrator ausfuehren."
    exit 0
  }
}
