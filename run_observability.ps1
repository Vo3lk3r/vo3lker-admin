[CmdletBinding()]
param(
  [string]$Workspace = (Resolve-Path $PSScriptRoot).Path
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$scriptPath = Join-Path $Workspace "01_CORE\observability\sync_observability.ps1"
if (-not (Test-Path -LiteralPath $scriptPath -PathType Leaf)) {
  throw "Missing observability sync script: $scriptPath"
}

Push-Location $Workspace
try {
  & pwsh -NoProfile -ExecutionPolicy Bypass -File $scriptPath -Workspace $Workspace
  exit $LASTEXITCODE
} finally {
  Pop-Location
}
