[CmdletBinding()]
param(
  [string]$Workspace = (Resolve-Path $PSScriptRoot).Path,
  [switch]$ApplyBackfill,
  [switch]$NormalizeVerification
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$scriptPath = Join-Path $Workspace "01_CORE\command_bus\maintain_queue.ps1"
if (-not (Test-Path -LiteralPath $scriptPath -PathType Leaf)) {
  throw "Missing command bus hygiene script: $scriptPath"
}

& $scriptPath -Workspace $Workspace -ApplyBackfill:$ApplyBackfill -NormalizeVerification:$NormalizeVerification
if (Get-Variable -Name LASTEXITCODE -Scope Global -ErrorAction SilentlyContinue) {
  exit $global:LASTEXITCODE
}
exit 0
