[CmdletBinding()]
param(
  [string]$Workspace = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

function Read-JsonFile {
  param([string]$Path)
  if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
    return $null
  }
  try {
    return Get-Content -LiteralPath $Path -Raw | ConvertFrom-Json -Depth 50
  } catch {
    return $null
  }
}

function Write-JsonFile {
  param([string]$Path, $Payload, [int]$Depth = 20)
  $parent = Split-Path -Parent $Path
  if (-not (Test-Path -LiteralPath $parent)) {
    New-Item -ItemType Directory -Force -Path $parent | Out-Null
  }
  $Payload | ConvertTo-Json -Depth $Depth | Set-Content -LiteralPath $Path -Encoding UTF8
}

function Get-OutputBase {
  param([string]$Root, [object[]]$Preference)
  foreach ($candidate in $Preference) {
    $abs = Join-Path $Root $candidate
    if (Test-Path -LiteralPath $abs -PathType Container) {
      return $abs
    }
  }
  return (Join-Path $Root "output")
}

function Resolve-WorkspaceScopedPath {
  param(
    [string]$WorkspaceRoot,
    [string]$PreferredPath,
    [string]$FallbackPath
  )

  if (-not [string]::IsNullOrWhiteSpace($PreferredPath)) {
    try {
      $resolvedPreferred = [System.IO.Path]::GetFullPath($PreferredPath)
      $resolvedWorkspace = [System.IO.Path]::GetFullPath($WorkspaceRoot)
      if ($resolvedPreferred.StartsWith($resolvedWorkspace, [System.StringComparison]::OrdinalIgnoreCase)) {
        return $resolvedPreferred
      }
    } catch {
      # ignore malformed paths and fall back to workspace-local path
    }
  }

  return [System.IO.Path]::GetFullPath($FallbackPath)
}

function Get-CommandBusVerificationSummary {
  param($CommandBusQueue)

  $entries = if ($CommandBusQueue -and $CommandBusQueue.entries) { @($CommandBusQueue.entries) } else { @() }
  $verified = @($entries | Where-Object { $_.PSObject.Properties["verification"] -and $_.verification.status -eq "verified" }).Count
  $verificationFailed = @($entries | Where-Object { $_.PSObject.Properties["verification"] -and $_.verification.status -eq "verification_failed" }).Count
  $approvalRequired = @($entries | Where-Object { $_.status -eq "approval_required" }).Count
  $blocked = @($entries | Where-Object { $_.status -eq "blocked" }).Count
  $latestVerified = @(
    $entries |
      Where-Object { $_.PSObject.Properties["verification"] } |
      Sort-Object updated_at_utc -Descending |
      Select-Object -First 1
  )[0]

  return [pscustomobject]@{
    total_entries = @($entries).Count
    verified = $verified
    verification_failed = $verificationFailed
    approval_required = $approvalRequired
    blocked = $blocked
    latest_verification_status = if ($latestVerified) { $latestVerified.verification.status } else { "none" }
    latest_request_id = if ($latestVerified) { $latestVerified.request_id } else { $null }
    latest_run_id = if ($latestVerified) { $latestVerified.run_id } else { $null }
  }
}

if (-not (Test-Path -LiteralPath $Workspace -PathType Container)) {
  throw "Workspace missing: $Workspace"
}

$configPath = Join-Path $Workspace "01_CORE\state_engine\state_engine_config.json"
$config = Read-JsonFile -Path $configPath
if ($null -eq $config) {
  throw "Missing or invalid state engine config: $configPath"
}

$dataRoot = Join-Path $Workspace $config.data_root
$outputBase = Get-OutputBase -Root $Workspace -Preference $config.output_root_preference

New-Item -ItemType Directory -Force -Path $dataRoot | Out-Null

$systemStatePath = Join-Path $dataRoot $config.files.system_state
$lastRunsPath = Join-Path $dataRoot $config.files.last_runs
$moduleStatusPath = Join-Path $dataRoot $config.files.module_status
$currentStatePath = Join-Path $dataRoot $config.files.current_state
$stateHistoryPath = Join-Path $dataRoot $config.files.state_history
$latestPath = Join-Path $dataRoot $config.files.latest

$systemState = Read-JsonFile -Path $systemStatePath
$lastRuns = Read-JsonFile -Path $lastRunsPath
$moduleStatus = Read-JsonFile -Path $moduleStatusPath
$latestState = Read-JsonFile -Path $latestPath
$commandBusLatestPath = Join-Path $Workspace "01_CORE\command_bus\data\latest.json"
$commandBusQueuePath = Join-Path $Workspace "01_CORE\command_bus\data\current_queue.json"
$commandBusHistoryPath = Join-Path $Workspace "01_CORE\command_bus\data\command_history.jsonl"
$commandBusLatest = Read-JsonFile -Path $commandBusLatestPath
$commandBusQueue = Read-JsonFile -Path $commandBusQueuePath
$agentRegistryLatest = Read-JsonFile -Path (Join-Path $Workspace "01_CORE\agent_registry\data\latest.json")
$commandBusVerification = Get-CommandBusVerificationSummary -CommandBusQueue $commandBusQueue
$commandBusQueuePointer = Resolve-WorkspaceScopedPath -WorkspaceRoot $Workspace -PreferredPath $(if ($commandBusLatest) { $commandBusLatest.queue_file } else { $null }) -FallbackPath $commandBusQueuePath
$commandBusHistoryPointer = Resolve-WorkspaceScopedPath -WorkspaceRoot $Workspace -PreferredPath $(if ($commandBusLatest) { $commandBusLatest.history_file } else { $null }) -FallbackPath $commandBusHistoryPath

$orchestratorRunDir = if ($lastRuns -and $lastRuns.orchestrator_core) { $lastRuns.orchestrator_core.latest_run_dir } else { $null }
$orchestratorReport = if ($lastRuns -and $lastRuns.orchestrator_core) { $lastRuns.orchestrator_core.report } else { $null }
$inventoryLatest = Read-JsonFile -Path (Join-Path $outputBase "inventory\latest.json")
$openAIMigrationLatest = Read-JsonFile -Path (Join-Path $outputBase "task_logs\openai_migration\latest.json")

$moduleEntries = @()
if ($moduleStatus -and $moduleStatus.modules) {
  $moduleEntries = @($moduleStatus.modules)
}

$passCount = @($moduleEntries | Where-Object { $_.status -in @("pass", "ok") }).Count
$warnCount = @($moduleEntries | Where-Object { $_.status -eq "warn" }).Count
$failCount = @($moduleEntries | Where-Object { $_.status -eq "fail" }).Count
$skippedCount = @($moduleEntries | Where-Object { $_.status -eq "skipped" }).Count
$unknownCount = @($moduleEntries | Where-Object { $_.status -notin @("pass", "ok", "warn", "fail", "skipped") }).Count

$currentState = [pscustomobject]@{
  schema_version = "1.0.0"
  updated_at_utc = (Get-Date).ToUniversalTime().ToString("o")
  workspace = $Workspace
  output_base = $outputBase
  orchestrator = [pscustomobject]@{
    run_dir = $orchestratorRunDir
    report = $orchestratorReport
    overall_status = if ($systemState -and $systemState.orchestrator) { $systemState.orchestrator.overall_status } else { "unknown" }
  }
  module_summary = [pscustomobject]@{
    total = @($moduleEntries).Count
    pass = $passCount
    warn = $warnCount
    fail = $failCount
    skipped = $skippedCount
    unknown = $unknownCount
  }
  modules = $moduleEntries
  pointers = [pscustomobject]@{
    system_state = $systemStatePath
    last_runs = $lastRunsPath
    module_status = $moduleStatusPath
    agent_registry_latest = if ($agentRegistryLatest) { $agentRegistryLatest.current_registry } else { $null }
    command_bus_latest = $commandBusQueuePointer
    command_bus_history = $commandBusHistoryPointer
    inventory_latest = if ($inventoryLatest) { $inventoryLatest.aggregate_report } else { $null }
    openai_migration_latest = if ($openAIMigrationLatest) { $openAIMigrationLatest.report_json } else { $null }
  }
  control_plane = [pscustomobject]@{
    agent_registry = [pscustomobject]@{
      available = [bool]$agentRegistryLatest
      last_run_id = if ($agentRegistryLatest) { $agentRegistryLatest.last_run_id } else { $null }
    }
    command_bus = [pscustomobject]@{
      available = [bool]$commandBusLatest
      status = if ($commandBusLatest) { $commandBusLatest.status } else { "uninitialized" }
      queue_depth = if ($commandBusLatest) { $commandBusLatest.queue_depth } else { 0 }
      active_request_id = if ($commandBusLatest) { $commandBusLatest.active_request_id } else { $null }
      last_event = if ($commandBusLatest) { $commandBusLatest.last_event } else { $null }
      verification = $commandBusVerification
    }
  }
}

Write-JsonFile -Path $currentStatePath -Payload $currentState -Depth 20

$historyAnchor = if ($orchestratorRunDir) { $orchestratorRunDir } else { $currentState.updated_at_utc }
$shouldAppendHistory = $true
if ($latestState -and $latestState.last_history_anchor -eq $historyAnchor) {
  $shouldAppendHistory = $false
}

if ($shouldAppendHistory) {
  $historyEntry = [pscustomobject]@{
    recorded_at_utc = (Get-Date).ToUniversalTime().ToString("o")
    history_anchor = $historyAnchor
    orchestrator_status = $currentState.orchestrator.overall_status
    module_summary = $currentState.module_summary
    modules = @($moduleEntries | ForEach-Object {
      [pscustomobject]@{
        id = $_.id
        status = $_.status
      }
    })
  }
  Add-Content -LiteralPath $stateHistoryPath -Value ($historyEntry | ConvertTo-Json -Depth 10 -Compress)
}

$latest = [pscustomobject]@{
  updated_at_utc = (Get-Date).ToUniversalTime().ToString("o")
  current_state = $currentStatePath
  state_history = $stateHistoryPath
  last_history_anchor = $historyAnchor
}
Write-JsonFile -Path $latestPath -Payload $latest -Depth 10

[pscustomobject]@{
  current_state = $currentStatePath
  state_history = $stateHistoryPath
  latest = $latestPath
  overall_status = $currentState.orchestrator.overall_status
  module_total = $currentState.module_summary.total
  module_warn = $currentState.module_summary.warn
  module_fail = $currentState.module_summary.fail
} | ConvertTo-Json -Depth 10
