<#
.SYNOPSIS
Install scheduled tasks for one-command workflow automation.
#>
[CmdletBinding()]
param(
  [switch]$Install,
  [switch]$Uninstall
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path -LiteralPath "$PSScriptRoot\..").Path
$Runner = Join-Path $RepoRoot "tools\workflow_one_command.ps1"

if (-not (Test-Path -LiteralPath $Runner)) {
  throw "missing_runner_script"
}

function New-Task {
  param(
    [string]$Name,
    [string]$Mode,
    [string]$Schedule,
    [string]$StartTime,
    [string]$Modifier
  )
  $tr = ('cmd /c ""C:\Program Files\PowerShell\7\pwsh.exe" -NoProfile -ExecutionPolicy Bypass -File "{0}" -Mode {1} -Limit 3"' -f $Runner, $Mode)
  if ($Schedule -eq "HOURLY") {
    schtasks /Create /TN $Name /TR $tr /SC HOURLY /MO $Modifier /ST $StartTime /F | Out-Null
  }
  else {
    schtasks /Create /TN $Name /TR $tr /SC DAILY /ST $StartTime /F | Out-Null
  }
}

if ($Uninstall) {
  schtasks /Delete /TN "VO3LK3R\Autopilot\Workflow_Daily_0205" /F 2>$null | Out-Null
  schtasks /Delete /TN "VO3LK3R\Autopilot\Workflow_Batch_3h" /F 2>$null | Out-Null
  schtasks /Delete /TN "VO3LK3R\Autopilot\Workflow_QAOnly_1h" /F 2>$null | Out-Null
  Write-Host "workflow tasks removed" -ForegroundColor Yellow
  exit 0
}

if (-not $Install) {
  Write-Host "Use -Install or -Uninstall." -ForegroundColor Yellow
  exit 0
}

New-Task -Name "VO3LK3R\Autopilot\Workflow_Daily_0205" -Mode "daily" -Schedule "DAILY" -StartTime "02:05" -Modifier "1"
New-Task -Name "VO3LK3R\Autopilot\Workflow_Batch_3h" -Mode "batch" -Schedule "HOURLY" -StartTime "01:10" -Modifier "3"
New-Task -Name "VO3LK3R\Autopilot\Workflow_QAOnly_1h" -Mode "qa-only" -Schedule "HOURLY" -StartTime "00:35" -Modifier "1"

Write-Host "workflow tasks installed" -ForegroundColor Green
schtasks /Query /TN "VO3LK3R\Autopilot\Workflow_Daily_0205" /V /FO LIST
schtasks /Query /TN "VO3LK3R\Autopilot\Workflow_Batch_3h" /V /FO LIST
schtasks /Query /TN "VO3LK3R\Autopilot\Workflow_QAOnly_1h" /V /FO LIST
