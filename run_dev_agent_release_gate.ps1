[CmdletBinding()]
param(
  [string]$Workspace = "",
  [switch]$StopDashboardAfterCheck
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

function Write-JsonFile {
  param([string]$Path, $Payload, [int]$Depth = 20)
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
    return Get-Content -LiteralPath $Path -Raw | ConvertFrom-Json -Depth 50
  } catch {
    return $null
  }
}

function Get-StepStatusFromExitCode {
  param(
    [int]$ExitCode,
    [string]$WarnPolicy = "none"
  )

  if ($ExitCode -eq 0) { return "PASS" }
  if ($WarnPolicy -eq "one_is_warn" -and $ExitCode -eq 1) { return "WARN" }
  return "BLOCK"
}

function Get-OverallStatus {
  param($Steps)

  if (@($Steps | Where-Object { $_.status -eq "BLOCK" }).Count -gt 0) {
    return "BLOCK"
  }
  if (@($Steps | Where-Object { $_.status -eq "WARN" }).Count -gt 0) {
    return "WARN"
  }
  return "PASS"
}

function New-StepResult {
  param(
    [string]$Name,
    [string]$ScriptPath = "",
    [string[]]$Arguments = @(),
    $ExitCode = $null,
    [string]$Status = "PASS",
    [string]$Summary = "",
    [string]$BlockedMessage = "",
    [string[]]$ArtifactPaths = @(),
    [bool]$CoverageReduced = $false
  )

  $nowUtc = (Get-Date).ToUniversalTime().ToString("o")
  return [pscustomobject]@{
    name = $Name
    script = $ScriptPath
    arguments = $Arguments
    started_at_utc = $nowUtc
    completed_at_utc = $nowUtc
    exit_code = $ExitCode
    status = $Status
    summary = $Summary
    blocked_message = $BlockedMessage
    artifact_paths = $ArtifactPaths
    coverage_reduced = $CoverageReduced
  }
}

function Get-NextAction {
  param(
    [string]$OverallStatus,
    $Steps,
    [bool]$DashboardStopped
  )

  $coverageReducedSteps = @($Steps | Where-Object { $_.coverage_reduced })

  if ($OverallStatus -eq "BLOCK") {
    $blockers = @($Steps | Where-Object { $_.status -eq "BLOCK" } | ForEach-Object { $_.name })
    return "Resolve blocking checks ({0}) and rerun .\\run_dev_agent_release_gate.ps1." -f ($blockers -join ", ")
  }

  if ($OverallStatus -eq "WARN") {
    $warns = @($Steps | Where-Object { $_.status -eq "WARN" } | ForEach-Object { $_.name })
    $dashboardHint = if ($DashboardStopped) { "dashboard already stopped" } else { "dashboard still running" }
    return "Review warning checks ({0}), decide whether current repo state is acceptable, then rerun gate or proceed with stage/commit prep; {1}." -f ($warns -join ", "), $dashboardHint
  }

  if ($DashboardStopped) {
    return "Gate passed and dashboard was stopped; continue with .\\run_dev_agent_stage_plan.ps1 or .\\run_dev_agent_release_prep.ps1."
  }

  if (@($coverageReducedSteps).Count -gt 0) {
    $reduced = @($coverageReducedSteps | ForEach-Object { $_.name })
    return "Gate passed with reduced coverage ({0}); continue with .\\run_dev_agent_stage_plan.ps1 or .\\run_dev_agent_release_prep.ps1 after reviewing branch-specific skipped checks." -f ($reduced -join ", ")
  }

  return "Gate passed; continue with .\\run_dev_agent_stage_plan.ps1 or .\\run_dev_agent_release_prep.ps1. Use -StopDashboardAfterCheck if you want a clean stop at the end."
}

function Get-HostContext {
  param([string]$WorkspaceRoot)

  $hostName = $Host.Name
  $shellPath = ""
  try {
    $shellPath = (Get-Process -Id $PID -ErrorAction Stop).Path
  } catch {
    $shellPath = ""
  }

  $insideCodex = $false
  if ($WorkspaceRoot -match '\\\.codex\\\.sandbox\\cwd\\' -or $PWD.Path -match '\\\.codex\\\.sandbox\\cwd\\') {
    $insideCodex = $true
  }

  return [pscustomobject]@{
    computer_name = $env:COMPUTERNAME
    user_name = $env:USERNAME
    powershell_host = $hostName
    shell_path = $shellPath
    is_codex_job_shell = $insideCodex
    authoritative_release_host = (-not $insideCodex)
  }
}

function Get-HealthcheckLatestReportPath {
  param([string]$WorkspaceRoot)

  $root = Join-Path $WorkspaceRoot "output\task_logs\healthcheck"
  if (-not (Test-Path -LiteralPath $root -PathType Container)) {
    return $null
  }

  $report = Get-ChildItem -LiteralPath $root -Recurse -Filter report.json -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTimeUtc -Descending |
    Select-Object -First 1

  if ($report) { return $report.FullName }
  return $null
}

function Get-HealthcheckSummary {
  param([string]$ReportPath)

  $report = Read-JsonFile -Path $ReportPath
  if (-not $report) {
    return "healthcheck_report_missing"
  }

  $warnChecks = @()
  if ($report.PSObject.Properties.Name -contains "checks") {
    $warnChecks = @($report.checks | Where-Object { $_.status -eq "warn" } | Select-Object -First 2)
  }

  if (@($warnChecks).Count -gt 0) {
    $warnNames = @($warnChecks | ForEach-Object { $_.name })
    return "warn_checks={0}" -f ($warnNames -join ",")
  }

  $summary = $null
  if ($report.PSObject.Properties.Name -contains "summary") {
    $summary = $report.summary
  }
  if ($summary -and $summary.PSObject.Properties.Name -contains "warn" -and [int]$summary.warn -gt 0) {
    return "healthcheck_warn_count=$($summary.warn)"
  }
  return "healthcheck_report_present"
}

function Get-RepoGuardianSummary {
  param([string]$ReportPath)

  $report = Read-JsonFile -Path $ReportPath
  if (-not $report) {
    return "repo_guardian_report_missing"
  }

  $warningRules = @($report.warnings | Select-Object -First 2 | ForEach-Object { $_.rule })
  if (@($warningRules).Count -gt 0) {
    return "blocked={0}; warnings={1}; rules={2}" -f @($report.blocked).Count, @($report.warnings).Count, ($warningRules -join ",")
  }

  return "blocked={0}; warnings={1}" -f @($report.blocked).Count, @($report.warnings).Count
}

function Get-SelfTestSummary {
  param([string]$ReportPath)

  $report = Read-JsonFile -Path $ReportPath
  if (-not $report) {
    return "self_test_report_missing"
  }

  return "status={0}; exit_code={1}" -f $report.status, $report.exit_code
}

function Get-ObservabilitySummary {
  param(
    [string]$ObservabilityLatestPath,
    [string]$StatusPath
  )

  $observability = Read-JsonFile -Path $ObservabilityLatestPath
  $status = Read-JsonFile -Path $StatusPath

  $parts = New-Object System.Collections.Generic.List[string]
  if ($observability -and $observability.last_run_id) {
    $parts.Add("observability_last_run_id=$($observability.last_run_id)") | Out-Null
  }
  if ($status -and $status.status) {
    $parts.Add("dev_agent_status=$($status.status)") | Out-Null
  }
  if (@($parts).Count -eq 0) {
    return "observability_status_unavailable"
  }
  return ($parts -join "; ")
}

function Invoke-Step {
  param(
    [string]$Name,
    [string]$ScriptPath,
    [string[]]$Arguments = @(),
    [string]$WarnPolicy = "none",
    [scriptblock]$ArtifactResolver = $null,
    [scriptblock]$SummaryResolver = $null,
    [string]$BlockedMessage = ""
  )

  $startedAt = Get-Date
  $exitCode = 0
  $status = "PASS"
  $summary = ""
  $artifactPaths = @()

  try {
    & pwsh -NoProfile -ExecutionPolicy Bypass -File $ScriptPath @Arguments | Out-Null
    $exitCode = $LASTEXITCODE
  } catch {
    $exitCode = if ($LASTEXITCODE -ne $null -and $LASTEXITCODE -ne 0) { $LASTEXITCODE } else { 99 }
  }

  $status = Get-StepStatusFromExitCode -ExitCode $exitCode -WarnPolicy $WarnPolicy

  if ($ArtifactResolver) {
    $resolved = & $ArtifactResolver
    if ($resolved) {
      $artifactPaths = @($resolved | Where-Object { -not [string]::IsNullOrWhiteSpace($_) })
    }
  }

  if ($SummaryResolver) {
    $summary = [string](& $SummaryResolver $artifactPaths)
  }
  if ([string]::IsNullOrWhiteSpace($summary)) {
    $summary = "exit_code=$exitCode"
  }

  return [pscustomobject]@{
    name = $Name
    script = $ScriptPath
    arguments = $Arguments
    started_at_utc = $startedAt.ToUniversalTime().ToString("o")
    completed_at_utc = (Get-Date).ToUniversalTime().ToString("o")
    exit_code = $exitCode
    status = $status
    summary = $summary
    blocked_message = if ($status -eq "BLOCK") { $BlockedMessage } else { "" }
    artifact_paths = $artifactPaths
    coverage_reduced = $false
  }
}

function Invoke-ArtifactCheckStep {
  param(
    [string]$Name,
    [scriptblock]$ArtifactResolver,
    [scriptblock]$SummaryResolver,
    [string]$BlockedMessage,
    [scriptblock]$Validation = $null
  )

  $artifactPaths = @()
  if ($ArtifactResolver) {
    $resolved = & $ArtifactResolver
    if ($resolved) {
      $artifactPaths = @($resolved | Where-Object { -not [string]::IsNullOrWhiteSpace($_) })
    }
  }

  $exists = @($artifactPaths | Where-Object { Test-Path -LiteralPath $_ }).Count -gt 0
  $isValid = $exists
  if ($Validation -and $exists) {
    $isValid = [bool](& $Validation $artifactPaths)
  }

  $status = if ($isValid) { "PASS" } else { "BLOCK" }
  $summary = ""
  if ($SummaryResolver) {
    $summary = [string](& $SummaryResolver $artifactPaths)
  }
  if ([string]::IsNullOrWhiteSpace($summary)) {
    $summary = if ($isValid) { "artifact_check_passed" } else { "artifact_check_failed" }
  }

  return (New-StepResult -Name $Name -ExitCode $(if ($isValid) { 0 } else { 2 }) -Status $status -Summary $summary -BlockedMessage $(if ($status -eq "BLOCK") { $BlockedMessage } else { "" }) -ArtifactPaths $artifactPaths)
}

function Invoke-OptionalArtifactCheckStep {
  param(
    [string]$Name,
    [scriptblock]$ArtifactResolver,
    [scriptblock]$SummaryResolver,
    [string]$BlockedMessage,
    [scriptblock]$Validation = $null,
    [string]$MissingSummary = "optional_artifact_unavailable"
  )

  $resolved = & $ArtifactResolver
  $artifactPaths = @($resolved | Where-Object { -not [string]::IsNullOrWhiteSpace($_) })
  $hasExistingArtifacts = @($artifactPaths | Where-Object { Test-Path -LiteralPath $_ }).Count -gt 0
  if (-not $hasExistingArtifacts) {
    return (New-StepResult -Name $Name -ExitCode $null -Status "PASS" -Summary $MissingSummary -ArtifactPaths $artifactPaths -CoverageReduced $true)
  }

  return (Invoke-ArtifactCheckStep -Name $Name -ArtifactResolver $ArtifactResolver -SummaryResolver $SummaryResolver -BlockedMessage $BlockedMessage -Validation $Validation)
}

function Invoke-OptionalScriptStep {
  param(
    [string]$Name,
    [string]$ScriptPath,
    [string[]]$Arguments = @(),
    [string]$WarnPolicy = "none",
    [scriptblock]$ArtifactResolver = $null,
    [scriptblock]$SummaryResolver = $null,
    [string]$BlockedMessage = "",
    [string]$MissingSummary = "optional_check_unavailable"
  )

  if (-not (Test-Path -LiteralPath $ScriptPath -PathType Leaf)) {
    return (New-StepResult -Name $Name -ScriptPath $ScriptPath -Arguments $Arguments -ExitCode $null -Status "PASS" -Summary $MissingSummary -ArtifactPaths @() -CoverageReduced $true)
  }

  return (Invoke-Step -Name $Name -ScriptPath $ScriptPath -Arguments $Arguments -WarnPolicy $WarnPolicy -ArtifactResolver $ArtifactResolver -SummaryResolver $SummaryResolver -BlockedMessage $BlockedMessage)
}

function Convert-ReleaseReportToMarkdown {
  param($Payload)

  $lines = @(
    "# VO3LK3R Release Gate",
    "",
    "- checked_at_utc: $($Payload.checked_at_utc)",
    "- overall_status: $($Payload.status)",
    "- authoritative_release_host: $($Payload.host_context.authoritative_release_host)",
    "- shell: $($Payload.host_context.powershell_host)",
    "- dashboard_stopped: $($Payload.dashboard_stopped)",
    "- coverage_reduced: $($Payload.coverage_reduced)",
    "- next_action: $($Payload.next_action)",
    ""
  )

  $lines += "| step | status | exit_code | summary |"
  $lines += "|---|---|---:|---|"
  foreach ($step in $Payload.steps) {
    $lines += "| $($step.name) | $($step.status) | $($step.exit_code) | $($step.summary) |"
  }

  $warnSteps = @($Payload.steps | Where-Object { $_.status -eq "WARN" })
  if (@($warnSteps).Count -gt 0) {
    $lines += ""
    $lines += "## Warnings"
    $lines += ""
    foreach ($step in $warnSteps) {
      $lines += "- $($step.name): $($step.summary)"
    }
  }

  $coverageReducedSteps = @($Payload.steps | Where-Object { $_.coverage_reduced })
  if (@($coverageReducedSteps).Count -gt 0) {
    $lines += ""
    $lines += "## Reduced Coverage"
    $lines += ""
    foreach ($step in $coverageReducedSteps) {
      $lines += "- $($step.name): $($step.summary)"
    }
  }

  if (@($Payload.blocking_findings).Count -gt 0) {
    $lines += ""
    $lines += "## Blocking Findings"
    $lines += ""
    foreach ($finding in $Payload.blocking_findings) {
      $lines += "- $finding"
    }
  }

  $lines += ""
  $lines += "## Artifacts"
  $lines += ""
  foreach ($artifact in $Payload.artifacts) {
    $lines += "- $artifact"
  }

  return ($lines -join "`n")
}

$Workspace = Resolve-WorkspaceRoot -RequestedRoot $Workspace
$dataRoot = Join-Path $Workspace "01_CORE\dev_agent\data"
$runId = "release_gate_" + (Get-Date).ToUniversalTime().ToString("yyyyMMdd_HHmmss")
$reportJsonPath = Join-Path $dataRoot "release_gate_report.json"
$reportMdPath = Join-Path $dataRoot "release_gate_report.md"
$latestPath = Join-Path $dataRoot "release_gate_latest.json"

$manifestScript = Join-Path $Workspace "run_control_center_manifest.ps1"
$probeScript = Join-Path $Workspace "run_control_center_http_probe.ps1"
$healthcheckScript = Join-Path $Workspace "run_healthcheck_hardened.ps1"
$repoGuardianScript = Join-Path $Workspace "tools\repo_guardian\repo_guardian.ps1"
$selfTestScript = Join-Path $Workspace "01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1\scripts\self_test.ps1"
$observabilityScript = Join-Path $Workspace "run_observability.ps1"
$statusScript = Join-Path $Workspace "run_dev_agent_status.ps1"
$startDashboardScript = Join-Path $Workspace "01_CORE\monitoring\scripts\start_dashboard.ps1"
$stopDashboardScript = Join-Path $Workspace "01_CORE\monitoring\scripts\stop_dashboard.ps1"

$steps = New-Object System.Collections.Generic.List[object]
$steps.Add((Invoke-OptionalArtifactCheckStep -Name "control_center_manifest" -ArtifactResolver {
      return @(Join-Path $Workspace "01_CORE\control_center\control_center_manifest.json")
    } -SummaryResolver {
      param($Artifacts)
      $json = Read-JsonFile -Path $Artifacts[0]
      if ($json -and $json.component -and $json.primary_server) {
        return "component={0}; server_port={1}" -f $json.component, $json.primary_server.port
      }
      return "manifest_result_unavailable"
    } -Validation {
      param($Artifacts)
      $json = Read-JsonFile -Path $Artifacts[0]
      return ($null -ne $json -and $json.component -and $json.primary_server -and $json.primary_server.port)
    } -BlockedMessage "Control-Center manifest invalid or missing required fields." -MissingSummary "optional_artifact_unavailable=control_center_manifest_missing")) | Out-Null

$steps.Add((Invoke-OptionalScriptStep -Name "dashboard_start" -ScriptPath $startDashboardScript -ArtifactResolver {
      return @(
        (Join-Path $Workspace "01_CORE\monitoring\logs\server.pid"),
        (Join-Path $Workspace "01_CORE\monitoring\logs\port.txt"),
        (Join-Path $Workspace "01_CORE\monitoring\logs\control_center_runtime.log")
      )
    } -SummaryResolver {
      param($Artifacts)
      $portFile = $Artifacts | Where-Object { $_ -like "*port.txt" } | Select-Object -First 1
      if ($portFile -and (Test-Path -LiteralPath $portFile -PathType Leaf)) {
        $port = (Get-Content -LiteralPath $portFile -Raw).Trim()
        return "dashboard_started_on_port=$port"
      }
      return "dashboard_start_completed"
    } -BlockedMessage "Dashboard start failed." -MissingSummary "optional_check_unavailable=start_dashboard_script_missing")) | Out-Null

$steps.Add((Invoke-OptionalScriptStep -Name "control_center_http_probe" -ScriptPath $probeScript -WarnPolicy "one_is_warn" -ArtifactResolver {
      return @(Join-Path $Workspace "01_CORE\dev_agent\data\control_center_probe_latest.json")
    } -SummaryResolver {
      param($Artifacts)
      $json = Read-JsonFile -Path $Artifacts[0]
      if ($json) {
        return "overall_status={0}; failed={1}" -f $json.overall_status, $json.summary.failed
      }
      return "probe_result_unavailable"
    } -BlockedMessage "Dashboard HTTP endpoints are not healthy." -MissingSummary "optional_check_unavailable=http_probe_script_missing")) | Out-Null

$steps.Add((Invoke-OptionalScriptStep -Name "healthcheck" -ScriptPath $healthcheckScript -WarnPolicy "one_is_warn" -ArtifactResolver {
      return @(Get-HealthcheckLatestReportPath -WorkspaceRoot $Workspace)
    } -SummaryResolver {
      param($Artifacts)
      if (@($Artifacts).Count -eq 0) { return "healthcheck_artifact_not_found" }
      return Get-HealthcheckSummary -ReportPath $Artifacts[0]
    } -BlockedMessage "Workspace healthcheck returned a blocking failure." -MissingSummary "optional_check_unavailable=healthcheck_script_missing")) | Out-Null

if (Test-Path -LiteralPath $repoGuardianScript -PathType Leaf) {
  $steps.Add((Invoke-Step -Name "repo_guardian_preflight" -ScriptPath $repoGuardianScript -Arguments @("-Mode", "preflight") -WarnPolicy "one_is_warn" -ArtifactResolver {
        return @(Join-Path $Workspace "tools\repo_guardian\out\repo_guardian_preflight_latest.json")
      } -SummaryResolver {
        param($Artifacts)
        return Get-RepoGuardianSummary -ReportPath $Artifacts[0]
      } -BlockedMessage "Repo Guardian detected a blocked condition.")) | Out-Null
} else {
  $steps.Add((Invoke-OptionalArtifactCheckStep -Name "repo_guardian_preflight" -ArtifactResolver {
        return @(Join-Path $Workspace "tools\repo_guardian\out\repo_guardian_preflight_latest.json")
      } -SummaryResolver {
        param($Artifacts)
        return "artifact_only_{0}" -f (Get-RepoGuardianSummary -ReportPath $Artifacts[0])
      } -Validation {
        param($Artifacts)
        $report = Read-JsonFile -Path $Artifacts[0]
        if (-not $report) { return $false }
        return (($report.exit_code -eq 0) -or (($report.blocked | Measure-Object).Count -eq 0 -and ($report.warnings | Measure-Object).Count -eq 0))
      } -BlockedMessage "Repo Guardian artifact indicates a blocked condition." -MissingSummary "optional_artifact_unavailable=repo_guardian_latest_missing")) | Out-Null
}

$steps.Add((Invoke-Step -Name "runner_self_test" -ScriptPath $selfTestScript -ArtifactResolver {
      return @(Join-Path $Workspace "01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1\data\self_test_latest.json")
    } -SummaryResolver {
      param($Artifacts)
      return Get-SelfTestSummary -ReportPath $Artifacts[0]
    } -BlockedMessage "Runner self-test did not complete successfully.")) | Out-Null

if (Test-Path -LiteralPath $observabilityScript -PathType Leaf) {
  $steps.Add((Invoke-Step -Name "observability_sync" -ScriptPath $observabilityScript -Arguments @("-Workspace", $Workspace) -ArtifactResolver {
        return @(Join-Path $Workspace "01_CORE\observability\data\latest.json")
      } -SummaryResolver {
        param($Artifacts)
        $json = Read-JsonFile -Path $Artifacts[0]
        if ($json -and $json.last_run_id) {
          return "last_run_id=$($json.last_run_id)"
        }
        return "observability_result_unavailable"
      } -BlockedMessage "Observability sync failed.")) | Out-Null
} else {
  $steps.Add((Invoke-ArtifactCheckStep -Name "observability_sync" -ArtifactResolver {
        return @(Join-Path $Workspace "01_CORE\observability\data\latest.json")
      } -SummaryResolver {
        param($Artifacts)
        $json = Read-JsonFile -Path $Artifacts[0]
        if ($json -and $json.last_run_id) {
          return "artifact_only_last_run_id=$($json.last_run_id)"
        }
        return "observability_artifact_missing"
      } -Validation {
        param($Artifacts)
        $json = Read-JsonFile -Path $Artifacts[0]
        return ($null -ne $json -and $json.last_run_id)
      } -BlockedMessage "Observability artifact missing or invalid.")) | Out-Null
}

$steps.Add((Invoke-Step -Name "dev_agent_status_refresh" -ScriptPath $statusScript -Arguments @("-Workspace", $Workspace) -ArtifactResolver {
      return @(Join-Path $Workspace "01_CORE\dev_agent\data\dev_agent_status.json")
    } -SummaryResolver {
      param($Artifacts)
      $json = Read-JsonFile -Path $Artifacts[0]
      if ($json -and $json.status) {
        return "status=$($json.status)"
      }
      return "dev_agent_status_unavailable"
    } -BlockedMessage "Dev-agent status refresh failed.")) | Out-Null

if ($StopDashboardAfterCheck) {
  $steps.Add((Invoke-OptionalScriptStep -Name "dashboard_stop" -ScriptPath $stopDashboardScript -ArtifactResolver {
        return @(
          (Join-Path $Workspace "01_CORE\monitoring\logs\server.log"),
          (Join-Path $Workspace "01_CORE\monitoring\logs\control_center_runtime.log")
        )
      } -SummaryResolver {
        param($Artifacts)
        return "dashboard_stop_requested"
      } -BlockedMessage "Dashboard stop did not complete cleanly." -MissingSummary "optional_check_unavailable=stop_dashboard_script_missing")) | Out-Null
}

$statusJsonPath = Join-Path $Workspace "01_CORE\dev_agent\data\dev_agent_status.json"
$observabilityLatestPath = Join-Path $Workspace "01_CORE\observability\data\latest.json"
$statusPayload = Read-JsonFile -Path $statusJsonPath
if ($statusPayload) {
  $statusStep = @($steps | Where-Object { $_.name -eq "dev_agent_status_refresh" } | Select-Object -First 1)[0]
  if ($statusStep -and $statusPayload.status -eq "stale" -and $statusStep.status -eq "PASS") {
    $statusStep.status = "WARN"
    $statusStep.summary = "status=stale"
  } elseif ($statusStep -and $statusPayload.status -eq "degraded" -and $statusStep.status -eq "PASS") {
    $statusStep.status = "BLOCK"
    $statusStep.summary = "status=degraded"
    $statusStep.blocked_message = "Dev-agent status is degraded after release checks."
  }
}

$stepArray = foreach ($step in $steps) { $step }
$overallStatus = Get-OverallStatus -Steps $stepArray
$blockingFindings = @($stepArray | Where-Object { $_.status -eq "BLOCK" -and -not [string]::IsNullOrWhiteSpace($_.blocked_message) } | ForEach-Object { $_.blocked_message })
$coverageReduced = @($stepArray | Where-Object { $_.coverage_reduced }).Count -gt 0
$checkedAtUtc = (Get-Date).ToUniversalTime().ToString("o")
$artifacts = @($stepArray | ForEach-Object { @($_.artifact_paths) }) + @($reportJsonPath, $reportMdPath)
$artifacts = @($artifacts | Where-Object { -not [string]::IsNullOrWhiteSpace($_) } | Select-Object -Unique)

$payload = [pscustomobject]@{
  schema_version = "1.0.0"
  run_id = $runId
  checked_at_utc = $checkedAtUtc
  workspace = $Workspace
  status = $overallStatus
  dashboard_stopped = [bool]$StopDashboardAfterCheck
  coverage_reduced = $coverageReduced
  next_action = (Get-NextAction -OverallStatus $overallStatus -Steps $stepArray -DashboardStopped ([bool]$StopDashboardAfterCheck))
  host_context = (Get-HostContext -WorkspaceRoot $Workspace)
  summary = [pscustomobject]@{
    steps_total = @($stepArray).Count
    pass = @($stepArray | Where-Object { $_.status -eq "PASS" }).Count
    warn = @($stepArray | Where-Object { $_.status -eq "WARN" }).Count
    block = @($stepArray | Where-Object { $_.status -eq "BLOCK" }).Count
    coverage_reduced_steps = @($stepArray | Where-Object { $_.coverage_reduced } | ForEach-Object { $_.name })
    observability = (Get-ObservabilitySummary -ObservabilityLatestPath $observabilityLatestPath -StatusPath $statusJsonPath)
  }
  steps = $stepArray
  artifacts = $artifacts
  blocking_findings = $blockingFindings
}

Write-JsonFile -Path $reportJsonPath -Payload $payload -Depth 20
Set-Content -LiteralPath $reportMdPath -Encoding UTF8 -Value (Convert-ReleaseReportToMarkdown -Payload $payload)
Write-JsonFile -Path $latestPath -Payload ([pscustomobject]@{
  checked_at_utc = $checkedAtUtc
  run_id = $runId
  status = $overallStatus
  dashboard_stopped = [bool]$StopDashboardAfterCheck
  coverage_reduced = $coverageReduced
  next_action = (Get-NextAction -OverallStatus $overallStatus -Steps $stepArray -DashboardStopped ([bool]$StopDashboardAfterCheck))
  report_json = $reportJsonPath
  report_md = $reportMdPath
}) -Depth 10

& pwsh -NoProfile -ExecutionPolicy Bypass -File $statusScript -Workspace $Workspace | Out-Null

$payload | ConvertTo-Json -Depth 20
if ($overallStatus -eq "BLOCK") { exit 2 }
if ($overallStatus -eq "WARN") { exit 1 }
exit 0
