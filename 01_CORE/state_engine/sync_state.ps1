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

$orchestratorRunDir = if ($lastRuns -and $lastRuns.orchestrator_core) { $lastRuns.orchestrator_core.latest_run_dir } else { $null }
$orchestratorReport = if ($lastRuns -and $lastRuns.orchestrator_core) { $lastRuns.orchestrator_core.report } else { $null }
$inventoryLatest = Read-JsonFile -Path (Join-Path $outputBase "inventory\latest.json")
$openAIMigrationLatest = Read-JsonFile -Path (Join-Path $outputBase "task_logs\openai_migration\latest.json")

$moduleEntries = @()
if ($moduleStatus -and $moduleStatus.modules) {
  $moduleEntries = @($moduleStatus.modules)
}

$passCount = @($moduleEntries | Where-Object { $_.status -eq "pass" }).Count
$warnCount = @($moduleEntries | Where-Object { $_.status -eq "warn" }).Count
$failCount = @($moduleEntries | Where-Object { $_.status -eq "fail" }).Count
$unknownCount = @($moduleEntries | Where-Object { $_.status -notin @("pass", "warn", "fail") }).Count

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
    unknown = $unknownCount
  }
  modules = $moduleEntries
  pointers = [pscustomobject]@{
    system_state = $systemStatePath
    last_runs = $lastRunsPath
    module_status = $moduleStatusPath
    inventory_latest = if ($inventoryLatest) { $inventoryLatest.aggregate_report } else { $null }
    openai_migration_latest = if ($openAIMigrationLatest) { $openAIMigrationLatest.report_json } else { $null }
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
