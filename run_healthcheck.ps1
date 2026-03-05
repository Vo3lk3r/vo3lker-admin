[CmdletBinding()]
param(
  [int]$WarnDiskFreeGB = 100,
  [double]$WarnMemoryAvailableGB = 4.0,
  [int]$LogRetentionDays = 30,
  [string[]]$IgnoreWarnChecks = @()
)

$ErrorActionPreference = "Stop"
$workspace = $PSScriptRoot
$scriptPath = Join-Path $workspace "tools\healthcheck\healthcheck.ps1"

if (-not (Test-Path -LiteralPath $scriptPath)) {
  Write-Error "Missing script: $scriptPath"
}

& $scriptPath -Workspace $workspace -WarnDiskFreeGB $WarnDiskFreeGB -WarnMemoryAvailableGB $WarnMemoryAvailableGB -LogRetentionDays $LogRetentionDays -IgnoreWarnChecks $IgnoreWarnChecks
exit $LASTEXITCODE
