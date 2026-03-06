[CmdletBinding()]
param(
  [Parameter(Mandatory = $true)][ValidateSet("enqueue", "enqueue-dispatch", "dispatch-next", "snapshot")][string]$Command,
  [string]$Task = "",
  [ValidateSet("B", "C")][string]$Mode = "B",
  [string]$RequestedBy = "operator",
  [string]$Note = "",
  [string]$Workspace = (Resolve-Path $PSScriptRoot).Path
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$scriptPath = Join-Path $Workspace "01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1\scripts\command_bus.ps1"
if (-not (Test-Path -LiteralPath $scriptPath -PathType Leaf)) {
  throw "Missing command bus script: $scriptPath"
}

$invokeParams = @{
  Command = $Command
  WorkspaceRoot = $Workspace
  Task = $Task
  Mode = $Mode
  RequestedBy = $RequestedBy
  Note = $Note
}

& $scriptPath @invokeParams
exit $LASTEXITCODE
