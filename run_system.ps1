[CmdletBinding()]
param(
  [string]$Workspace = $PSScriptRoot,
  [switch]$DryRun,
  [switch]$SkipHealthcheck,
  [switch]$SkipRepoGuardian,
  [switch]$SkipOpenAIPreflight,
  [switch]$SkipAgentRegistry,
  [switch]$SkipInventory,
  [switch]$SkipStateEngine,
  [switch]$SkipObservability,
  [switch]$SkipDailyRun
)

$ErrorActionPreference = "Stop"

$scriptPath = Join-Path $Workspace "01_CORE\orchestrator\invoke_orchestrator_core.ps1"
if (-not (Test-Path -LiteralPath $scriptPath -PathType Leaf)) {
  throw "Missing script: $scriptPath"
}

$invokeParams = @{
  Workspace = $Workspace
  DryRun = [bool]$DryRun
  SkipHealthcheck = [bool]$SkipHealthcheck
  SkipRepoGuardian = [bool]$SkipRepoGuardian
  SkipOpenAIPreflight = [bool]$SkipOpenAIPreflight
  SkipAgentRegistry = [bool]$SkipAgentRegistry
  SkipInventory = [bool]$SkipInventory
  SkipStateEngine = [bool]$SkipStateEngine
  SkipObservability = [bool]$SkipObservability
  SkipDailyRun = [bool]$SkipDailyRun
}

& $scriptPath @invokeParams
exit $LASTEXITCODE
