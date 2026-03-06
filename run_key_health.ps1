[CmdletBinding()]
param(
  [string]$EnvPath = "C:\Users\volke\Vo3lk3r\01_SYSTEM\SECRETS\clean\.env"
)

$ErrorActionPreference = "Stop"

$scriptPath = Join-Path $PSScriptRoot "tools\healthcheck\key_health_and_notify.ps1"
if (-not (Test-Path -LiteralPath $scriptPath -PathType Leaf)) {
  throw "Missing script: $scriptPath"
}

& pwsh -NoProfile -ExecutionPolicy Bypass -File $scriptPath -EnvPath $EnvPath
exit $LASTEXITCODE
