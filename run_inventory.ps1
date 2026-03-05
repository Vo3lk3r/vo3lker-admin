[CmdletBinding()]
param(
  [string]$Workspace = $PSScriptRoot,
  [switch]$CiSafe,
  [int]$Retries = 2
)

$ErrorActionPreference = "Stop"

$scriptPath = Join-Path $Workspace "tools\bootstrap\bootstrap_runner.ps1"
if (-not (Test-Path -LiteralPath $scriptPath)) {
  throw "Missing script: $scriptPath"
}

& $scriptPath -Workspace $Workspace -CiSafe:$CiSafe -Retries $Retries
exit $LASTEXITCODE
