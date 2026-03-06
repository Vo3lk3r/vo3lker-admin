[CmdletBinding()]
param(
  [string]$Workspace = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path,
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

function Get-StepSkipMap {
  return @{
    healthcheck = [bool]$SkipHealthcheck
    repo_guardian = [bool]$SkipRepoGuardian
    openai_migration = [bool]$SkipOpenAIPreflight
    agent_registry = [bool]$SkipAgentRegistry
    command_bus = [bool]$SkipCommandBus
    inventory = [bool]$SkipInventory
    state_engine = [bool]$SkipStateEngine
    observability = [bool]$SkipObservability
    daily_run = [bool]$SkipDailyRun
  }
}

function Resolve-StepStatus {
  param([int]$ExitCode)
  if ($ExitCode -eq 0) { return "pass" }
  if ($ExitCode -eq 1) { return "warn" }
  return "fail"
}

function Write-JsonFile {
  param([string]$Path, $Payload, [int]$Depth = 10)
  $parent = Split-Path -Parent $Path
  if (-not (Test-Path -LiteralPath $parent)) {
    New-Item -ItemType Directory -Force -Path $parent | Out-Null
  }
  $Payload | ConvertTo-Json -Depth $Depth | Set-Content -LiteralPath $Path -Encoding UTF8
}

function Read-JsonFile {
  param([string]$Path)
  if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
    return $null
  }
  try {
    return Get-Content -LiteralPath $Path -Raw | ConvertFrom-Json -Depth 30
  } catch {
    return $null
  }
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

function Invoke-OrchestratorStep {
  param(
    [string]$WorkspaceRoot,
    [pscustomobject]$Step,
    [bool]$DryRunMode
  )

  $resolvedPath = Join-Path $WorkspaceRoot $Step.path
  if (-not (Test-Path -LiteralPath $resolvedPath -PathType Leaf)) {
    return [pscustomobject]@{
      id = $Step.id
      name = $Step.name
      status = "fail"
      exit_code = 2
      path = $resolvedPath
      args = @($Step.args)
      started_at_utc = (Get-Date).ToUniversalTime().ToString("o")
      finished_at_utc = (Get-Date).ToUniversalTime().ToString("o")
      duration_ms = 0
      message = "step script missing"
    }
  }

  $started = Get-Date
  if ($DryRunMode) {
    return [pscustomobject]@{
      id = $Step.id
      name = $Step.name
      status = "dry_run"
      exit_code = 0
      path = $resolvedPath
      args = @($Step.args)
      started_at_utc = $started.ToUniversalTime().ToString("o")
      finished_at_utc = (Get-Date).ToUniversalTime().ToString("o")
      duration_ms = 0
      message = "step skipped by DryRun"
    }
  }

  Push-Location $WorkspaceRoot
  try {
    $commandOutput = & pwsh -NoProfile -ExecutionPolicy Bypass -File $resolvedPath @($Step.args) 2>&1
    $exitCode = $LASTEXITCODE
  } finally {
    Pop-Location
  }

  $finished = Get-Date
  $message = if ($exitCode -eq 0) { "step completed" } elseif ($exitCode -eq 1) { "step completed with warnings" } else { "step failed" }
  $outputPreview = @($commandOutput | ForEach-Object { $_.ToString().Trim() } | Where-Object { $_ -ne "" } | Select-Object -First 5)
  if (@($outputPreview).Count -gt 0) {
    $message = "$message; output=" + ($outputPreview -join " | ")
  }
  return [pscustomobject]@{
    id = $Step.id
    name = $Step.name
    status = (Resolve-StepStatus -ExitCode $exitCode)
    exit_code = $exitCode
    path = $resolvedPath
    args = @($Step.args)
    started_at_utc = $started.ToUniversalTime().ToString("o")
    finished_at_utc = $finished.ToUniversalTime().ToString("o")
    duration_ms = [math]::Round(($finished - $started).TotalMilliseconds, 0)
    message = $message
  }
}

function Get-StepArgs {
  param([pscustomobject]$Step)

  $args = @($Step.args)
  if ($Step.id -eq "command_bus") {
    if ($CommandBusEnqueueDispatch) {
      if ([string]::IsNullOrWhiteSpace($CommandBusTask)) {
        throw "CommandBusEnqueueDispatch requires CommandBusTask."
      }
      $args = @(
        "-Command", "enqueue-dispatch",
        "-Task", $CommandBusTask,
        "-Mode", $CommandBusMode,
        "-RequestedBy", "orchestrator_core"
      )
    } elseif ($CommandBusDispatch) {
      $args = @("-Command", "dispatch-next")
    } elseif (-not [string]::IsNullOrWhiteSpace($CommandBusTask)) {
      $args = @(
        "-Command", "enqueue",
        "-Task", $CommandBusTask,
        "-Mode", $CommandBusMode,
        "-RequestedBy", "orchestrator_core"
      )
    } else {
      $args = @("-Command", "snapshot")
    }
  }
  return $args
}

function Invoke-StateEngineSync {
  param([string]$WorkspaceRoot)

  $syncScript = Join-Path $WorkspaceRoot "01_CORE\state_engine\sync_state.ps1"
  if (-not (Test-Path -LiteralPath $syncScript -PathType Leaf)) {
    throw "Missing state engine sync script: $syncScript"
  }

  Push-Location $WorkspaceRoot
  try {
    $null = & pwsh -NoProfile -ExecutionPolicy Bypass -File $syncScript -Workspace $WorkspaceRoot 2>&1
    if ($LASTEXITCODE -ne 0) {
      throw "State engine sync failed with exit code $LASTEXITCODE"
    }
  } finally {
    Pop-Location
  }
}

function Invoke-ObservabilitySync {
  param([string]$WorkspaceRoot)

  $syncScript = Join-Path $WorkspaceRoot "01_CORE\observability\sync_observability.ps1"
  if (-not (Test-Path -LiteralPath $syncScript -PathType Leaf)) {
    throw "Missing observability sync script: $syncScript"
  }

  Push-Location $WorkspaceRoot
  try {
    $null = & pwsh -NoProfile -ExecutionPolicy Bypass -File $syncScript -Workspace $WorkspaceRoot 2>&1
    if ($LASTEXITCODE -gt 1) {
      throw "Observability sync failed with exit code $LASTEXITCODE"
    }
  } finally {
    Pop-Location
  }
}

if (-not (Test-Path -LiteralPath $Workspace -PathType Container)) {
  throw "Workspace missing: $Workspace"
}

$configPath = Join-Path $Workspace "01_CORE\orchestrator\system_orchestrator_config.json"
$config = Read-JsonFile -Path $configPath
if ($null -eq $config) {
  throw "Missing or invalid orchestrator config: $configPath"
}

$outputBase = Get-OutputBase -Root $Workspace -Preference $config.output_root_preference
$reportRoot = Join-Path $outputBase "system_reports"
$stamp = (Get-Date).ToUniversalTime().ToString("yyyyMMdd_HHmmss")
$runDir = Join-Path $reportRoot ("run_" + $stamp)
$logPath = Join-Path $runDir "orchestrator_core.log"
$reportPath = Join-Path $runDir "report.json"
$summaryPath = Join-Path $runDir "summary.md"

New-Item -ItemType Directory -Force -Path $runDir | Out-Null
"UTC_START=$((Get-Date).ToUniversalTime().ToString('o'))" | Set-Content -LiteralPath $logPath -Encoding UTF8

$skipMap = Get-StepSkipMap
$stepResults = New-Object System.Collections.Generic.List[object]

foreach ($step in $config.steps) {
  if (-not $step.enabled_by_default) { continue }
  if ($skipMap.ContainsKey($step.id) -and $skipMap[$step.id]) {
    $stepResults.Add([pscustomobject]@{
      id = $step.id
      name = $step.name
      status = "skipped"
      exit_code = 0
      path = (Join-Path $Workspace $step.path)
      args = @(Get-StepArgs -Step $step)
      started_at_utc = (Get-Date).ToUniversalTime().ToString("o")
      finished_at_utc = (Get-Date).ToUniversalTime().ToString("o")
      duration_ms = 0
      message = "step skipped by parameter"
    }) | Out-Null
    Add-Content -LiteralPath $logPath -Value ("[{0}] skipped {1}" -f ((Get-Date).ToUniversalTime().ToString("o")), $step.id)
    continue
  }

  $step.args = @(Get-StepArgs -Step $step)
  $result = Invoke-OrchestratorStep -WorkspaceRoot $Workspace -Step $step -DryRunMode:$DryRun
  $stepResults.Add($result) | Out-Null
  Add-Content -LiteralPath $logPath -Value ("[{0}] {1} status={2} exit={3}" -f ((Get-Date).ToUniversalTime().ToString("o")), $step.id, $result.status, $result.exit_code)
}

$passCount = @($stepResults | Where-Object { $_.status -eq "pass" }).Count
$warnCount = @($stepResults | Where-Object { $_.status -eq "warn" }).Count
$failCount = @($stepResults | Where-Object { $_.status -eq "fail" }).Count
$skipCount = @($stepResults | Where-Object { $_.status -in @("skipped", "dry_run") }).Count
$overallStatus = if ($failCount -gt 0) { "fail" } elseif ($warnCount -gt 0) { "warn" } else { "ok" }

$agentMetadata = Read-JsonFile -Path (Join-Path $Workspace "01_CORE\agent_registry\agent_metadata.json")
$agentRegistry = Read-JsonFile -Path (Join-Path $Workspace "01_CORE\agent_registry\data\current_registry.json")
$agentRegistryLatest = Read-JsonFile -Path (Join-Path $Workspace "01_CORE\agent_registry\data\latest.json")
$observabilityLatest = Read-JsonFile -Path (Join-Path $Workspace "01_CORE\observability\data\latest.json")
$latestInventory = Read-JsonFile -Path (Join-Path $outputBase "inventory\latest.json")
$latestOpenAI = Read-JsonFile -Path (Join-Path $outputBase "task_logs\openai_migration\latest.json")

$stateRoot = Join-Path $Workspace $config.state_root
$systemStatePath = Join-Path $stateRoot "system_state.json"
$lastRunsPath = Join-Path $stateRoot "last_runs.json"
$moduleStatusPath = Join-Path $stateRoot "module_status.json"
$orchestratorStatePath = Join-Path $Workspace "01_CORE\orchestrator\data\system_orchestrator_state.json"

$generatedAtUtc = (Get-Date).ToUniversalTime().ToString("o")
$stepArray = $stepResults.ToArray()
$healthcheckStep = @($stepArray | Where-Object { $_.id -eq "healthcheck" } | Select-Object -First 1)[0]
$repoGuardianStep = @($stepArray | Where-Object { $_.id -eq "repo_guardian" } | Select-Object -First 1)[0]
$openAIMigrationStep = @($stepArray | Where-Object { $_.id -eq "openai_migration" } | Select-Object -First 1)[0]
$agentRegistryStep = @($stepArray | Where-Object { $_.id -eq "agent_registry" } | Select-Object -First 1)[0]
$commandBusStep = @($stepArray | Where-Object { $_.id -eq "command_bus" } | Select-Object -First 1)[0]
$inventoryStep = @($stepArray | Where-Object { $_.id -eq "inventory" } | Select-Object -First 1)[0]
$stateEngineStep = @($stepArray | Where-Object { $_.id -eq "state_engine" } | Select-Object -First 1)[0]
$observabilityStep = @($stepArray | Where-Object { $_.id -eq "observability" } | Select-Object -First 1)[0]
$dailyRunStep = @($stepArray | Where-Object { $_.id -eq "daily_run" } | Select-Object -First 1)[0]

$agentMetadataCount = if ($agentMetadata) { [int]$agentMetadata.count } else { 0 }
$registryAgentCount = if ($agentRegistry) { [int]$agentRegistry.summary.counts.total } else { 0 }
$inventoryLatestRun = if ($latestInventory) { $latestInventory.latest_run_dir } else { $null }
$openAIPreflightLatestRun = if ($latestOpenAI) { $latestOpenAI.latest_run_dir } else { $null }
$agentRegistryLatestRun = if ($agentRegistryLatest) { $agentRegistryLatest.last_run_id } else { $null }
$commandBusLatest = Read-JsonFile -Path (Join-Path $Workspace "01_CORE\command_bus\data\latest.json")
$commandBusQueue = Read-JsonFile -Path (Join-Path $Workspace "01_CORE\command_bus\data\current_queue.json")
$commandBusVerification = Get-CommandBusVerificationSummary -CommandBusQueue $commandBusQueue
$observabilityLatestRun = if ($observabilityLatest) { $observabilityLatest.last_run_id } else { $null }
$orchestratorMode = if ($DryRun) { "dry_run" } else { "apply" }
$commandBusOperation = if ($CommandBusEnqueueDispatch) { "enqueue_dispatch" } elseif ($CommandBusDispatch) { "dispatch" } elseif (-not [string]::IsNullOrWhiteSpace($CommandBusTask)) { "enqueue" } else { "snapshot" }
$safetyEngineStatus = if ($repoGuardianStep) { $repoGuardianStep.status } else { "unknown" }
$observabilityEngineStatus = if ($observabilityStep) { $observabilityStep.status } elseif ($healthcheckStep) { $healthcheckStep.status } else { "unknown" }
$agentRegistryStatus = if ($agentRegistryStep) { $agentRegistryStep.status } elseif ($agentRegistry) { $agentRegistry.registry_status } else { "unknown" }
$commandBusStatus = if ($commandBusStep) { $commandBusStep.status } elseif ($commandBusLatest) { "pass" } else { "unknown" }
$autopilotEngineStatus = if ($dailyRunStep) { $dailyRunStep.status } else { "unknown" }
$memoryEngineStatus = if ($stateEngineStep) { $stateEngineStep.status } else { "planned" }
$openAIReportPath = if ($latestOpenAI) { $latestOpenAI.report_json } else { $null }
$agentRegistryReportPath = if ($agentRegistryLatest) { $agentRegistryLatest.current_registry } else { $null }
$commandBusReportPath = if ($commandBusLatest) { $commandBusLatest.queue_file } else { $null }
$observabilityReportPath = if ($observabilityLatest) { $observabilityLatest.current_observability } else { $null }
$inventoryReportPath = if ($latestInventory) { $latestInventory.aggregate_report } else { $null }
$openAIMigrationStatus = if ($openAIMigrationStep) { $openAIMigrationStep.status } else { "unknown" }
$inventoryStatus = if ($inventoryStep) { $inventoryStep.status } else { "unknown" }

$report = [pscustomobject]@{
  schema_version = "1.0.0"
  generated_at_utc = $generatedAtUtc
  workspace = $Workspace
  output_base = $outputBase
  run_dir = $runDir
  overall_status = $overallStatus
  summary = [pscustomobject]@{
    pass = $passCount
    warn = $warnCount
    fail = $failCount
    skipped = $skipCount
    total = @($stepArray).Count
  }
  steps = $stepArray
  module_context = [pscustomobject]@{
    agent_metadata_count = $agentMetadataCount
    registry_agent_count = $registryAgentCount
    agent_registry_latest = $agentRegistryLatestRun
    command_bus_status = $commandBusStatus
    command_bus_operation = $commandBusOperation
    command_bus_queue_depth = if ($commandBusLatest) { $commandBusLatest.queue_depth } else { 0 }
    command_bus_active_request_id = if ($commandBusLatest) { $commandBusLatest.active_request_id } else { $null }
    observability_latest = $observabilityLatestRun
    inventory_latest = $inventoryLatestRun
    openai_preflight_latest = $openAIPreflightLatestRun
  }
  verification_summary = [pscustomobject]@{
    command_bus = $commandBusVerification
  }
}

$systemState = [pscustomobject]@{
  system = "VO3LK3R Autonomous AI System"
  orchestrator = [pscustomobject]@{
    mode = $orchestratorMode
    overall_status = $overallStatus
    last_run_dir = $runDir
    updated_at_utc = $generatedAtUtc
  }
  engines = [pscustomobject]@{
    orchestrator_core = $overallStatus
    safety_engine = $safetyEngineStatus
    observability_engine = $observabilityEngineStatus
    memory_engine = $memoryEngineStatus
    agent_registry = $agentRegistryStatus
    command_bus = $commandBusStatus
    autopilot_engine = $autopilotEngineStatus
  }
}

$lastRuns = [pscustomobject]@{
  updated_at_utc = $generatedAtUtc
  orchestrator_core = [pscustomobject]@{
    latest_run_dir = $runDir
    report = $reportPath
    summary_markdown = $summaryPath
    status = $overallStatus
  }
  healthcheck = $healthcheckStep
  repo_guardian = $repoGuardianStep
  openai_migration = $openAIMigrationStep
  agent_registry = $agentRegistryStep
  command_bus = $commandBusStep
  inventory = $inventoryStep
  state_engine = $stateEngineStep
  observability = $observabilityStep
  daily_run = $dailyRunStep
  verification_summary = [pscustomobject]@{
    command_bus = $commandBusVerification
  }
}

$moduleStatus = [pscustomobject]@{
  updated_at_utc = $generatedAtUtc
  modules = @(
    [pscustomobject]@{ id = "orchestrator_core"; status = $overallStatus; report = $reportPath },
    [pscustomobject]@{ id = "healthcheck"; status = $observabilityEngineStatus; report = (Join-Path $Workspace "output\task_logs\healthcheck") },
    [pscustomobject]@{ id = "repo_guardian"; status = $safetyEngineStatus; report = (Join-Path $Workspace "tools\repo_guardian\out\repo_guardian_preflight_latest.json") },
    [pscustomobject]@{ id = "openai_migration"; status = $openAIMigrationStatus; report = $openAIReportPath },
    [pscustomobject]@{ id = "agent_registry"; status = $agentRegistryStatus; report = $agentRegistryReportPath },
    [pscustomobject]@{ id = "command_bus"; status = $commandBusStatus; report = $commandBusReportPath },
    [pscustomobject]@{ id = "inventory"; status = $inventoryStatus; report = $inventoryReportPath },
    [pscustomobject]@{ id = "state_engine"; status = $memoryEngineStatus; report = (Join-Path $Workspace "01_CORE\state_engine\data\current_state.json") },
    [pscustomobject]@{ id = "observability"; status = $observabilityEngineStatus; report = $observabilityReportPath },
    [pscustomobject]@{ id = "daily_run"; status = $autopilotEngineStatus; report = (Join-Path $Workspace "tools\daily_run.ps1") }
  )
}

Write-JsonFile -Path $reportPath -Payload $report -Depth 20
Write-JsonFile -Path $systemStatePath -Payload $systemState -Depth 12
Write-JsonFile -Path $lastRunsPath -Payload $lastRuns -Depth 12
Write-JsonFile -Path $moduleStatusPath -Payload $moduleStatus -Depth 12
Write-JsonFile -Path $orchestratorStatePath -Payload $report -Depth 20

# Run one final sync after writing orchestrator state so current_state/history
# reflect the completed run instead of a previous intermediate snapshot.
if (-not $DryRun) {
  Invoke-StateEngineSync -WorkspaceRoot $Workspace
  Invoke-ObservabilitySync -WorkspaceRoot $Workspace
}

@(
  "# VO3LK3R Orchestrator Core Summary",
  "",
  "- Generated (UTC): $($report.generated_at_utc)",
  "- Workspace: $Workspace",
  "- Output Base: $outputBase",
  "- Run Directory: $runDir",
  "- Overall Status: $overallStatus",
  "",
  "## Step Summary",
  "- Pass: $passCount",
  "- Warn: $warnCount",
  "- Fail: $failCount",
  "- Skipped: $skipCount",
  "",
  "## Steps"
) + @($stepResults | ForEach-Object { "- $($_.name): $($_.status) (exit=$($_.exit_code))" }) | Set-Content -LiteralPath $summaryPath -Encoding UTF8

[ordered]@{
  overall_status = $overallStatus
  run_dir = $runDir
  report = $reportPath
  summary = $summaryPath
  system_state = $systemStatePath
  last_runs = $lastRunsPath
  module_status = $moduleStatusPath
} | ConvertTo-Json -Depth 10
