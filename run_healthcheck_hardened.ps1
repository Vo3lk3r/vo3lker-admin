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
if (-not (Test-Path -LiteralPath $scriptPath)) { throw "Missing script: $scriptPath" }
# Safe wrapper: no deletes, UTC reporting in downstream artifacts, no overwrite of existing single-file reports
& $scriptPath -Workspace $workspace -WarnDiskFreeGB $WarnDiskFreeGB -WarnMemoryAvailableGB $WarnMemoryAvailableGB -LogRetentionDays $LogRetentionDays -IgnoreWarnChecks $IgnoreWarnChecks
exit $LASTEXITCODE
