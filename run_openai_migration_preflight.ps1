[CmdletBinding()]
param(
  [string]$Workspace = $PSScriptRoot
)

$ErrorActionPreference = "Stop"

$scriptPath = Join-Path $Workspace "tools\openai\migration_preflight.ps1"
if (-not (Test-Path -LiteralPath $scriptPath)) {
  throw "Missing script: $scriptPath"
}

& $scriptPath -Workspace $Workspace
exit $LASTEXITCODE
