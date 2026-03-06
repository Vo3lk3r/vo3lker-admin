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

function Get-LatestHealthcheckReport {
  param([string]$WorkspaceRoot)
  $base = Join-Path $WorkspaceRoot "output\task_logs\healthcheck"
  if (-not (Test-Path -LiteralPath $base -PathType Container)) {
    return $null
  }
  $latest = Get-ChildItem -LiteralPath $base -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
  if ($null -eq $latest) {
    return $null
  }
  $reportPath = Join-Path $latest.FullName "report.json"
  $report = Read-JsonFile -Path $reportPath
  if ($null -eq $report) {
    return $null
  }
  return [pscustomobject]@{
    path = $reportPath
    report = $report
  }
}

function Get-GuardianFindings {
  param($GuardianReport)
  $rows = New-Object System.Collections.Generic.List[object]
  if ($null -eq $GuardianReport) {
    return @()
  }
  foreach ($item in @($GuardianReport.blocked)) {
    $rows.Add([pscustomobject]@{
      source = "repo_guardian"
      severity = "fail"
      rule = [string]$item.rule
      message = [string]$item.message
      path = [string]$item.path
    }) | Out-Null
  }
  foreach ($item in @($GuardianReport.warnings)) {
    $rows.Add([pscustomobject]@{
      source = "repo_guardian"
      severity = "warn"
      rule = [string]$item.rule
      message = [string]$item.message
      path = [string]$item.path
    }) | Out-Null
  }
  return @($rows.ToArray())
}

function Get-HealthcheckFindings {
  param($HealthReport)
  $rows = New-Object System.Collections.Generic.List[object]
  if ($null -eq $HealthReport) {
    return @()
  }
  foreach ($item in @($HealthReport.checks)) {
    $status = [string]$item.status
    if ($status -notin @("warn", "fail")) { continue }
    $rows.Add([pscustomobject]@{
      source = "healthcheck"
      severity = $status
      rule = [string]$item.name
      message = [string]$item.message
      path = [string]$HealthReport.run_dir
    }) | Out-Null
  }
  return @($rows.ToArray())
}

function Get-DashboardStatus {
  param([string]$WorkspaceRoot)
  $logsRoot = Join-Path $WorkspaceRoot "01_CORE\monitoring\logs"
  $portPath = Join-Path $logsRoot "port.txt"
  $pidPath = Join-Path $logsRoot "server.pid"
  $port = $null
  $serverPid = $null
  $running = $false

  function Test-DashboardEndpoint {
    param([int]$CandidatePort)
    if ($CandidatePort -le 0) { return $false }
    try {
      $resp = Invoke-WebRequest -Uri "http://127.0.0.1:$CandidatePort/api/status" -TimeoutSec 3
      return ($resp.StatusCode -eq 200)
    } catch {
      return $false
    }
  }

  function Resolve-ListeningPortForPid {
    param([int]$Pid)
    if ($Pid -le 0) { return $null }
    try {
      $conn = Get-NetTCPConnection -LocalAddress 127.0.0.1 -State Listen -OwningProcess $Pid -ErrorAction Stop |
        Select-Object -First 1
      if ($conn -and $conn.LocalPort -gt 0) { return [int]$conn.LocalPort }
    } catch {
    }
    try {
      $line = netstat -ano -p tcp |
        Select-String -Pattern "127\.0\.0\.1:(\d+)\s+LISTENING\s+$Pid\s*$" |
        Select-Object -First 1
      if ($line -and $line.Matches.Count -gt 0) {
        $candidate = [int]$line.Matches[0].Groups[1].Value
        if ($candidate -gt 0) { return $candidate }
      }
    } catch {
    }
    return $null
  }

  if (Test-Path -LiteralPath $portPath -PathType Leaf) {
    $rawPort = (Get-Content -LiteralPath $portPath -Raw).Trim()
    if ($rawPort -match '^\d+$') {
      $port = [int]$rawPort
    }
  }
  if (Test-Path -LiteralPath $pidPath -PathType Leaf) {
    $rawPid = (Get-Content -LiteralPath $pidPath -Raw).Trim()
    if ($rawPid -match '^\d+$') {
      $serverPid = [int]$rawPid
      try {
        $taskList = tasklist /FI "PID eq $serverPid" 2>$null
        $running = (($taskList | Out-String) -match [string]$serverPid) -and (($taskList | Out-String) -notmatch "No tasks are running")
      } catch {
        $running = $false
      }
    }
  }

  if (($null -eq $port) -and $serverPid) {
    $port = Resolve-ListeningPortForPid -Pid $serverPid
  }

  $endpointHealthy = $false
  if ($port) {
    $endpointHealthy = Test-DashboardEndpoint -CandidatePort $port
    if ($endpointHealthy) {
      $running = $true
    }
  }

  $status = if ($endpointHealthy) { "ok" } elseif ($port -or $serverPid) { "warn" } else { "warn" }
  $dashboardUrl = if ($port) { "http://127.0.0.1:$port/dashboard.html" } else { $null }
  $apiStatusUrl = if ($port) { "http://127.0.0.1:$port/api/status" } else { $null }
  return [pscustomobject]@{
    status = $status
    port = $port
    pid = $serverPid
    running = $running
    dashboard_url = $dashboardUrl
    api_status_url = $apiStatusUrl
  }
}

function Get-LatestCommandBusHygiene {
  param([string]$OutputBase)
  $base = Join-Path $OutputBase "task_logs\command_bus_hygiene"
  if (-not (Test-Path -LiteralPath $base -PathType Container)) {
    return $null
  }
  $latest = Get-ChildItem -LiteralPath $base -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
  if ($null -eq $latest) {
    return $null
  }
  $summaryPath = Join-Path $latest.FullName "summary.json"
  $summary = Read-JsonFile -Path $summaryPath
  if ($null -eq $summary) {
    return $null
  }
  return [pscustomobject]@{
    path = $summaryPath
    report = $summary
    run_dir = $latest.FullName
  }
}

function Get-AgentKernelCapabilities {
  param([string]$WorkspaceRoot)
  $scriptPath = Join-Path $WorkspaceRoot "01_CORE\agent_kernel\kernel_core.py"
  if (-not (Test-Path -LiteralPath $scriptPath -PathType Leaf)) {
    return [pscustomobject]@{
      available = $false
      path = $scriptPath
      report = $null
      error = "kernel_core_missing"
    }
  }

  try {
    $raw = & python $scriptPath --capabilities 2>&1
    $exitCode = if ($null -ne $LASTEXITCODE) { [int]$LASTEXITCODE } else { 0 }
    if ($exitCode -ne 0) {
      return [pscustomobject]@{
        available = $false
        path = $scriptPath
        report = $null
        error = ("capabilities_exit_{0}" -f $exitCode)
      }
    }
    $report = ($raw | Out-String).Trim() | ConvertFrom-Json -Depth 20
    if ($null -eq $report) {
      return [pscustomobject]@{
        available = $false
        path = $scriptPath
        report = $null
        error = "capabilities_empty"
      }
    }
    return [pscustomobject]@{
      available = $true
      path = $scriptPath
      report = $report
      error = $null
    }
  } catch {
    return [pscustomobject]@{
      available = $false
      path = $scriptPath
      report = $null
      error = $_.Exception.Message
    }
  }
}

if (-not (Test-Path -LiteralPath $Workspace -PathType Container)) {
  throw "Workspace missing: $Workspace"
}

$configPath = Join-Path $Workspace "01_CORE\observability\observability_config.json"
$config = Read-JsonFile -Path $configPath
if ($null -eq $config) {
  throw "Missing or invalid observability config: $configPath"
}

$generatedAtUtc = (Get-Date).ToUniversalTime().ToString("o")
$outputBase = Get-OutputBase -Root $Workspace -Preference $config.output_root_preference
$dataRoot = Join-Path $Workspace $config.data_root
$reportRoot = Join-Path $outputBase "system_reports\observability"
$runId = "obs_" + (Get-Date).ToUniversalTime().ToString("yyyyMMdd_HHmmss")
$runDir = Join-Path $reportRoot $runId
$reportPath = Join-Path $runDir "report.json"
$summaryPath = Join-Path $runDir "summary.md"
$currentPath = Join-Path $dataRoot "current_observability.json"
$summaryJsonPath = Join-Path $dataRoot "observability_summary.json"
$latestPath = Join-Path $dataRoot "latest.json"
$historyPath = Join-Path $dataRoot "observability_history.jsonl"
$compatStatusPath = Join-Path $Workspace $config.monitoring_status_file

New-Item -ItemType Directory -Force -Path $runDir | Out-Null

$currentState = Read-JsonFile -Path (Join-Path $Workspace "01_CORE\state_engine\data\current_state.json")
$lastRuns = Read-JsonFile -Path (Join-Path $Workspace "01_CORE\state_engine\data\last_runs.json")
$moduleStatus = Read-JsonFile -Path (Join-Path $Workspace "01_CORE\state_engine\data\module_status.json")
$registrySummary = Read-JsonFile -Path (Join-Path $Workspace "01_CORE\agent_registry\data\registry_summary.json")
$registryLatest = Read-JsonFile -Path (Join-Path $Workspace "01_CORE\agent_registry\data\latest.json")
$guardianReport = Read-JsonFile -Path (Join-Path $Workspace "tools\repo_guardian\out\repo_guardian_preflight_latest.json")
$inventoryLatest = Read-JsonFile -Path (Join-Path $outputBase "inventory\latest.json")
$inventoryAggregate = $null
if ($inventoryLatest) {
  $inventoryAggregate = Read-JsonFile -Path $inventoryLatest.aggregate_report
}
$openAILatest = Read-JsonFile -Path (Join-Path $outputBase "task_logs\openai_migration\latest.json")
$openAIReport = $null
if ($openAILatest) {
  $openAIReport = Read-JsonFile -Path $openAILatest.report_json
}
$healthLatest = Get-LatestHealthcheckReport -WorkspaceRoot $Workspace
$commandBusLatest = Read-JsonFile -Path (Join-Path $Workspace "01_CORE\command_bus\data\latest.json")
$commandBusQueue = Read-JsonFile -Path (Join-Path $Workspace "01_CORE\command_bus\data\current_queue.json")
$commandBusHygiene = Get-LatestCommandBusHygiene -OutputBase $outputBase
$agentKernelCapabilities = Get-AgentKernelCapabilities -WorkspaceRoot $Workspace
$dashboardStatus = Get-DashboardStatus -WorkspaceRoot $Workspace

$missingCritical = @()
if ($null -eq $currentState) { $missingCritical += "current_state" }
if ($null -eq $lastRuns) { $missingCritical += "last_runs" }
if ($null -eq $moduleStatus) { $missingCritical += "module_status" }

$missingOptional = @()
if ($null -eq $healthLatest) { $missingOptional += "healthcheck_latest" }
if ($null -eq $guardianReport) { $missingOptional += "repo_guardian_latest" }
if ($null -eq $registrySummary) { $missingOptional += "agent_registry_summary" }
if ($null -eq $inventoryAggregate) { $missingOptional += "inventory_aggregate" }
if ($null -eq $openAIReport) { $missingOptional += "openai_report" }
if ($null -eq $commandBusLatest) { $missingOptional += "command_bus_latest" }
if (-not $agentKernelCapabilities.available) { $missingOptional += "agent_kernel_capabilities" }

$syncStatus = if ($missingCritical.Count -gt 0) { "fail" } elseif ($missingOptional.Count -gt 0) { "warn" } else { "ok" }
$observedSystemStatus = if ($currentState -and $currentState.orchestrator) { [string]$currentState.orchestrator.overall_status } else { "unknown" }
$healthReport = if ($healthLatest) { $healthLatest.report } else { $null }
$currentStatePath = Join-Path $Workspace "01_CORE\state_engine\data\current_state.json"
$lastRunsPath = Join-Path $Workspace "01_CORE\state_engine\data\last_runs.json"
$moduleStatusPath = Join-Path $Workspace "01_CORE\state_engine\data\module_status.json"
$guardianReportPath = Join-Path $Workspace "tools\repo_guardian\out\repo_guardian_preflight_latest.json"
$registryCurrentPath = if ($registryLatest) { $registryLatest.current_registry } else { (Join-Path $Workspace "01_CORE\agent_registry\data\current_registry.json") }
$inventoryAggregatePath = if ($inventoryLatest) { $inventoryLatest.aggregate_report } else { $null }
$openAIReportPath = if ($openAILatest) { $openAILatest.report_json } else { $null }
$healthReportPath = if ($healthLatest) { $healthLatest.path } else { $null }
$commandBusLatestPath = Join-Path $Workspace "01_CORE\command_bus\data\latest.json"
$commandBusQueuePath = Join-Path $Workspace "01_CORE\command_bus\data\current_queue.json"
$commandBusHygienePath = if ($commandBusHygiene) { $commandBusHygiene.path } else { $null }
$agentKernelCapabilitiesPath = $agentKernelCapabilities.path
$orchestratorObservedStatus = if ($currentState) { [string]$currentState.orchestrator.overall_status } else { "unknown" }
$healthcheckSummary = if ($healthReport) { $healthReport.summary } else { $null }
$repoGuardianSummary = $null
if ($guardianReport) {
  $repoGuardianSummary = [pscustomobject]@{
    blocked = @($guardianReport.blocked).Count
    warnings = @($guardianReport.warnings).Count
    clean = [bool]$guardianReport.workspace.clean
  }
}
$inventorySummary = if ($inventoryAggregate) { $inventoryAggregate.summary } else { $null }
$inventorySectionStatus = if ($inventoryAggregate) { $inventoryAggregate.section_status } else { $null }
$openAIMigrationSummary = if ($openAIReport) { $openAIReport.summary } else { $null }
$commandBusVerificationSummary = if ($currentState -and $currentState.control_plane -and $currentState.control_plane.command_bus) {
  $currentState.control_plane.command_bus.verification
} else {
  $null
}
$commandBusHygieneSummary = if ($commandBusHygiene) { $commandBusHygiene.report } else { $null }
$agentKernelSummary = if ($agentKernelCapabilities.available) {
  [pscustomobject]@{
    root = $agentKernelCapabilities.report.root
    gateway_url = $agentKernelCapabilities.report.gateway_url
    gateway_reachable = $agentKernelCapabilities.report.gateway_reachable
    local_tools = $agentKernelCapabilities.report.local_tools
    gateway_tools = $agentKernelCapabilities.report.gateway_tools
  }
} else {
  $null
}
$commandBusQueueSummary = if ($commandBusLatest) {
  [pscustomobject]@{
    status = $commandBusLatest.status
    queue_depth = $commandBusLatest.queue_depth
    last_event = $commandBusLatest.last_event
    counts = $commandBusLatest.counts
    last_result = $commandBusLatest.last_result
  }
} else {
  $null
}
$compatCpu = if ($healthReport) { [pscustomobject]@{ cores = $healthReport.system.cpu_ram.logical_processors } } else { [pscustomobject]@{ cores = $null } }
$compatRam = if ($healthReport) {
  [pscustomobject]@{
    total_mb = [int]([math]::Round($healthReport.system.cpu_ram.total_memory_gb * 1024))
    free_mb = [int]([math]::Round($healthReport.system.cpu_ram.free_memory_gb * 1024))
    used_mb = [int]([math]::Round(($healthReport.system.cpu_ram.total_memory_gb - $healthReport.system.cpu_ram.free_memory_gb) * 1024))
  }
} else {
  [pscustomobject]@{ total_mb = $null; free_mb = $null; used_mb = $null }
}
$compatDisk = if ($healthReport) {
  [pscustomobject]@{
    total_gb = $healthReport.disk.primary.total_gb
    used_gb = [math]::Round(($healthReport.disk.primary.total_gb - $healthReport.disk.primary.free_gb), 2)
    free_gb = $healthReport.disk.primary.free_gb
  }
} else {
  [pscustomobject]@{ total_gb = $null; used_gb = $null; free_gb = $null }
}

$findings = @(
  @(Get-HealthcheckFindings -HealthReport $healthReport)
  @(Get-GuardianFindings -GuardianReport $guardianReport)
) | Where-Object { $_ }

$moduleCounts = [ordered]@{ total = 0; pass = 0; warn = 0; fail = 0; skipped = 0; unknown = 0 }
foreach ($item in @($moduleStatus.modules)) {
  $moduleCounts.total++
  switch ([string]$item.status) {
    "pass" { $moduleCounts.pass++ }
    "ok" { $moduleCounts.pass++ }
    "warn" { $moduleCounts.warn++ }
    "fail" { $moduleCounts.fail++ }
    "skipped" { $moduleCounts.skipped++ }
    default { $moduleCounts.unknown++ }
  }
}

$engineSummary = [pscustomobject]@{
  orchestrator_core = $orchestratorObservedStatus
  safety_engine = @($moduleStatus.modules | Where-Object { $_.id -eq "repo_guardian" } | Select-Object -First 1).status
  observability_engine = $syncStatus
  memory_engine = @($moduleStatus.modules | Where-Object { $_.id -eq "state_engine" } | Select-Object -First 1).status
  agent_registry = @($moduleStatus.modules | Where-Object { $_.id -eq "agent_registry" } | Select-Object -First 1).status
  autopilot_engine = @($moduleStatus.modules | Where-Object { $_.id -eq "daily_run" } | Select-Object -First 1).status
}

$report = [pscustomobject]@{
  schema_version = "1.0.0"
  generated_at_utc = $generatedAtUtc
  workspace = $Workspace
  output_base = $outputBase
  sync_status = $syncStatus
  observed_system_status = $observedSystemStatus
  run_id = $runId
  run_dir = $runDir
  engine_summary = $engineSummary
  module_summary = [pscustomobject]$moduleCounts
  dashboard = $dashboardStatus
  findings = [pscustomobject]@{
    total = @($findings).Count
    fail = @($findings | Where-Object { $_.severity -eq "fail" }).Count
    warn = @($findings | Where-Object { $_.severity -eq "warn" }).Count
    items = @($findings)
  }
  sources = [pscustomobject]@{
    missing_critical = $missingCritical
    missing_optional = $missingOptional
    current_state = [pscustomobject]@{ available = [bool]($null -ne $currentState); path = $currentStatePath }
    last_runs = [pscustomobject]@{ available = [bool]($null -ne $lastRuns); path = $lastRunsPath }
    module_status = [pscustomobject]@{ available = [bool]($null -ne $moduleStatus); path = $moduleStatusPath }
    healthcheck = [pscustomobject]@{ available = [bool]($null -ne $healthLatest); path = $healthReportPath }
    repo_guardian = [pscustomobject]@{ available = [bool]($null -ne $guardianReport); path = $guardianReportPath }
    agent_registry = [pscustomobject]@{ available = [bool]($null -ne $registrySummary); path = $registryCurrentPath }
    command_bus_latest = [pscustomobject]@{ available = [bool]($null -ne $commandBusLatest); path = $commandBusLatestPath }
    command_bus_queue = [pscustomobject]@{ available = [bool]($null -ne $commandBusQueue); path = $commandBusQueuePath }
    command_bus_hygiene = [pscustomobject]@{ available = [bool]($null -ne $commandBusHygiene); path = $commandBusHygienePath }
    agent_kernel_capabilities = [pscustomobject]@{
      available = [bool]$agentKernelCapabilities.available
      path = $agentKernelCapabilitiesPath
      error = $agentKernelCapabilities.error
    }
    inventory = [pscustomobject]@{ available = [bool]($null -ne $inventoryAggregate); path = $inventoryAggregatePath }
    openai_migration = [pscustomobject]@{ available = [bool]($null -ne $openAIReport); path = $openAIReportPath }
  }
  views = [pscustomobject]@{
    current_state = $currentState
    healthcheck_summary = $healthcheckSummary
    repo_guardian_summary = $repoGuardianSummary
    agent_registry_summary = $registrySummary
    command_bus_queue_summary = $commandBusQueueSummary
    command_bus_verification_summary = $commandBusVerificationSummary
    command_bus_hygiene_summary = $commandBusHygieneSummary
    agent_kernel_capabilities = $agentKernelSummary
    inventory_summary = $inventorySummary
    inventory_section_status = $inventorySectionStatus
    openai_migration_summary = $openAIMigrationSummary
  }
  artifacts = [pscustomobject]@{
    report_json = $reportPath
    summary_md = $summaryPath
    current_observability = $currentPath
    latest_pointer = $latestPath
    monitoring_status = $compatStatusPath
  }
}

$compatStatus = [pscustomobject]@{
  CPU = $compatCpu
  RAM = $compatRam
  DISK = $compatDisk
  TIME = $generatedAtUtc
  observability = [pscustomobject]@{
    sync_status = $syncStatus
    observed_system_status = $observedSystemStatus
    module_summary = [pscustomobject]$moduleCounts
    findings_total = @($findings).Count
    dashboard_running = [bool]$dashboardStatus.running
    dashboard_url = $dashboardStatus.dashboard_url
    latest_report = $reportPath
  }
}

Write-JsonFile -Path $reportPath -Payload $report -Depth 30
Write-JsonFile -Path $currentPath -Payload $report -Depth 30
Write-JsonFile -Path $summaryJsonPath -Payload ([pscustomobject]@{
  generated_at_utc = $generatedAtUtc
  sync_status = $syncStatus
  observed_system_status = $observedSystemStatus
  module_summary = [pscustomobject]$moduleCounts
  findings = [pscustomobject]@{
    total = @($findings).Count
    fail = @($findings | Where-Object { $_.severity -eq "fail" }).Count
    warn = @($findings | Where-Object { $_.severity -eq "warn" }).Count
  }
  command_bus = [pscustomobject]@{
    queue = $commandBusQueueSummary
    verification = $commandBusVerificationSummary
    hygiene = if ($commandBusHygieneSummary) {
      [pscustomobject]@{
        legacy_entry_count = $commandBusHygieneSummary.legacy_entry_count
        normalization_candidate_count = $commandBusHygieneSummary.normalization_candidate_count
        backfill_applied = $commandBusHygieneSummary.backfill_applied
        normalization_applied = $commandBusHygieneSummary.normalization_applied
        latest_report = $commandBusHygienePath
      }
    } else {
      $null
    }
  }
  agent_kernel = $agentKernelSummary
  dashboard = $dashboardStatus
}) -Depth 15
Write-JsonFile -Path $compatStatusPath -Payload $compatStatus -Depth 12

$historyEntry = [ordered]@{
  recorded_at_utc = $generatedAtUtc
  run_id = $runId
  sync_status = $syncStatus
  observed_system_status = $observedSystemStatus
  module_total = $moduleCounts.total
  findings_total = @($findings).Count
  report_json = $reportPath
}
Add-Content -LiteralPath $historyPath -Value ($historyEntry | ConvertTo-Json -Depth 10 -Compress)

Write-JsonFile -Path $latestPath -Payload ([pscustomobject]@{
  updated_at_utc = $generatedAtUtc
  current_observability = $currentPath
  observability_summary = $summaryJsonPath
  observability_history = $historyPath
  latest_report = $reportPath
  latest_summary = $summaryPath
  last_run_id = $runId
}) -Depth 12

@(
  "# VO3LK3R Observability Summary",
  "",
  "- Generated (UTC): $generatedAtUtc",
  "- Sync Status: $syncStatus",
  "- Observed System Status: $observedSystemStatus",
  "- Run Directory: $runDir",
  "",
  "## Modules",
  "- Total: $($moduleCounts.total)",
  "- Pass: $($moduleCounts.pass)",
  "- Warn: $($moduleCounts.warn)",
  "- Fail: $($moduleCounts.fail)",
  "- Skipped: $($moduleCounts.skipped)",
  "- Unknown: $($moduleCounts.unknown)",
  "",
  "## Findings",
  "- Total: $(@($findings).Count)",
  "- Fail: $(@($findings | Where-Object { $_.severity -eq 'fail' }).Count)",
  "- Warn: $(@($findings | Where-Object { $_.severity -eq 'warn' }).Count)",
  "",
  "## Command Bus",
  "- Queue Depth: $([string]$(if ($commandBusQueueSummary) { $commandBusQueueSummary.queue_depth } else { $null }))",
  "- Verified: $([string]$(if ($commandBusVerificationSummary) { $commandBusVerificationSummary.verified } else { $null }))",
  "- Verification Failed: $([string]$(if ($commandBusVerificationSummary) { $commandBusVerificationSummary.verification_failed } else { $null }))",
  "- Legacy Entries: $([string]$(if ($commandBusHygieneSummary) { $commandBusHygieneSummary.legacy_entry_count } else { $null }))",
  "",
  "## Dashboard",
  "- Running: $([string]$dashboardStatus.running)",
  "- Port: $([string]$dashboardStatus.port)",
  "- URL: $([string]$dashboardStatus.dashboard_url)",
  "",
  "## Agent Kernel",
  "- Capabilities Available: $([string]$agentKernelCapabilities.available)",
  "- Gateway Reachable: $([string]$(if ($agentKernelSummary) { $agentKernelSummary.gateway_reachable } else { $null }))",
  "- Local Tools: $([string]$(if ($agentKernelSummary) { (@($agentKernelSummary.local_tools) -join ', ') } else { $null }))",
  "- Gateway Tools: $([string]$(if ($agentKernelSummary) { (@($agentKernelSummary.gateway_tools) -join ', ') } else { $null }))"
) | Set-Content -LiteralPath $summaryPath -Encoding UTF8

if ($syncStatus -eq "fail") { exit 2 }
if ($syncStatus -eq "warn") { exit 1 }
exit 0
