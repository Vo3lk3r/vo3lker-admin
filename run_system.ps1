[CmdletBinding()]
param(
  [string]$Workspace = "",
  [switch]$DryRun,
  [switch]$SkipHealthcheck,
  [switch]$SkipRepoGuardian,
  [switch]$SkipOpenAIPreflight,
  [switch]$SkipAgentRegistry,
  [switch]$SkipCommandBus,
  [switch]$SkipInventory,
  [switch]$SkipStateEngine,
  [switch]$SkipObservability,
  [switch]$SkipDailyRun,
  [string]$CommandBusTask = "",
  [ValidateSet("B", "C")][string]$CommandBusMode = "B",
  [switch]$CommandBusDispatch,
  [switch]$CommandBusEnqueueDispatch
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

function Resolve-WorkspaceRoot {
  param([string]$RequestedRoot)

  $candidates = New-Object System.Collections.Generic.List[string]
  if (-not [string]::IsNullOrWhiteSpace($RequestedRoot)) {
    $candidates.Add($RequestedRoot) | Out-Null
  }
  if (-not [string]::IsNullOrWhiteSpace($env:VO3LKR_ROOT)) {
    $candidates.Add($env:VO3LKR_ROOT) | Out-Null
  }
  $candidates.Add($PSScriptRoot) | Out-Null
  if (([string]$PSScriptRoot) -match '\\\.codex\\\.sandbox\\cwd\\' -and (Test-Path -LiteralPath "C:\Users\volke\Vo3lk3r\01_CORE" -PathType Container)) {
    $candidates.Add("C:\Users\volke\Vo3lk3r") | Out-Null
  }

  foreach ($candidate in $candidates) {
    if ([string]::IsNullOrWhiteSpace($candidate)) { continue }
    try {
      $resolved = (Resolve-Path -LiteralPath $candidate -ErrorAction Stop).Path
      if (Test-Path -LiteralPath (Join-Path $resolved "01_CORE") -PathType Container) {
        return $resolved
      }
    } catch {
      continue
    }
  }

  throw "Workspace root could not be resolved."
}

$Workspace = Resolve-WorkspaceRoot -RequestedRoot $Workspace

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
  SkipCommandBus = [bool]$SkipCommandBus
  SkipInventory = [bool]$SkipInventory
  SkipStateEngine = [bool]$SkipStateEngine
  SkipObservability = [bool]$SkipObservability
  SkipDailyRun = [bool]$SkipDailyRun
  CommandBusTask = $CommandBusTask
  CommandBusMode = $CommandBusMode
  CommandBusDispatch = [bool]$CommandBusDispatch
  CommandBusEnqueueDispatch = [bool]$CommandBusEnqueueDispatch
}

& $scriptPath @invokeParams
if (Get-Variable -Name LASTEXITCODE -Scope Global -ErrorAction SilentlyContinue) {
  exit $global:LASTEXITCODE
}
exit 0
