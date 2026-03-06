[CmdletBinding()]
param(
  [string]$Workspace = ""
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

function Test-ArtifactFresh {
  param(
    [string]$Path,
    [int]$MaxAgeHours = 24
  )

  if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
    return [pscustomobject]@{
      exists = $false
      fresh = $false
      last_write_time_utc = $null
    }
  }

  $item = Get-Item -LiteralPath $Path
  $lastWriteUtc = $item.LastWriteTimeUtc
  return [pscustomobject]@{
    exists = $true
    fresh = ((Get-Date).ToUniversalTime() - $lastWriteUtc).TotalHours -le $MaxAgeHours
    last_write_time_utc = $lastWriteUtc.ToString("o")
  }
}

$Workspace = Resolve-WorkspaceRoot -RequestedRoot $Workspace
$dataRoot = Join-Path $Workspace "01_CORE\dev_agent\data"
$runId = "dev_agent_status_" + (Get-Date).ToUniversalTime().ToString("yyyyMMdd_HHmmss")
$statusPath = Join-Path $dataRoot "dev_agent_status.json"
$latestPath = Join-Path $dataRoot "latest.json"
$historyPath = Join-Path $dataRoot "history.jsonl"
$verifyLatestPath = Join-Path $dataRoot "verify_latest.json"
$releaseGateLatestPath = Join-Path $dataRoot "release_gate_latest.json"

$systemMapPath = Join-Path $Workspace "01_CORE\system_map\out\SYSTEM_MAP.json"
$systemMapFeedPath = Join-Path $Workspace "01_CORE\strategy\system_map_feed.json"
$registrySummaryPath = Join-Path $Workspace "01_CORE\agent_registry\data\registry_summary.json"
$currentStatePath = Join-Path $Workspace "01_CORE\state_engine\data\current_state.json"
$observabilityLatestPath = Join-Path $Workspace "01_CORE\observability\data\latest.json"
$controlMenuPath = Join-Path $Workspace "run_control_menu.ps1"
$bootstrapPath = Join-Path $Workspace "run_dev_agent_bootstrap.ps1"
$controlCenterManifestPath = Join-Path $Workspace "01_CORE\control_center\control_center_manifest.json"

$registrySummary = Read-JsonFile -Path $registrySummaryPath
$currentState = Read-JsonFile -Path $currentStatePath
$observabilityLatest = Read-JsonFile -Path $observabilityLatestPath
$systemMap = Read-JsonFile -Path $systemMapPath
$verifyLatest = Read-JsonFile -Path $verifyLatestPath
$releaseGateLatest = Read-JsonFile -Path $releaseGateLatestPath
$controlCenterManifest = Read-JsonFile -Path $controlCenterManifestPath

$requiredArtifactNames = @(
  "system_map",
  "state_engine",
  "observability",
  "dev_agent_status",
  "verify"
)

$artifacts = [pscustomobject]@{
  system_map = [pscustomobject]@{
    path = $systemMapPath
    check = Test-ArtifactFresh -Path $systemMapPath
    module_count = if ($systemMap -and $systemMap.scan) { $systemMap.scan.count } else { $null }
    dependency_count = if ($systemMap -and $systemMap.dependencies) { $systemMap.dependencies.count } else { $null }
  }
  system_map_feed = [pscustomobject]@{
    path = $systemMapFeedPath
    check = Test-ArtifactFresh -Path $systemMapFeedPath
    required = $false
  }
  agent_registry = [pscustomobject]@{
    path = $registrySummaryPath
    check = Test-ArtifactFresh -Path $registrySummaryPath
    required = $false
    total_agents = if ($registrySummary) { $registrySummary.counts.total } else { $null }
    status = if ($registrySummary) { $registrySummary.status } else { "missing" }
  }
  state_engine = [pscustomobject]@{
    path = $currentStatePath
    check = Test-ArtifactFresh -Path $currentStatePath
    required = $true
    overall_status = if ($currentState) { $currentState.orchestrator.overall_status } else { $null }
  }
  observability = [pscustomobject]@{
    path = $observabilityLatestPath
    check = Test-ArtifactFresh -Path $observabilityLatestPath
    required = $true
    last_run_id = if ($observabilityLatest) { $observabilityLatest.last_run_id } else { $null }
  }
  dev_agent_status = [pscustomobject]@{
    path = $statusPath
    check = Test-ArtifactFresh -Path $statusPath
    required = $true
  }
  verify = [pscustomobject]@{
    path = $verifyLatestPath
    check = Test-ArtifactFresh -Path $verifyLatestPath
    required = $true
    overall_status = if ($verifyLatest) { $verifyLatest.overall_status } else { $null }
  }
  release_gate = [pscustomobject]@{
    path = $releaseGateLatestPath
    check = Test-ArtifactFresh -Path $releaseGateLatestPath
    required = $false
    overall_status = if ($releaseGateLatest) { $releaseGateLatest.status } else { $null }
  }
  control_menu = [pscustomobject]@{
    path = $controlMenuPath
    check = Test-ArtifactFresh -Path $controlMenuPath -MaxAgeHours (24 * 365 * 10)
    required = $false
  }
  bootstrap_runner = [pscustomobject]@{
    path = $bootstrapPath
    check = Test-ArtifactFresh -Path $bootstrapPath -MaxAgeHours (24 * 365 * 10)
    required = $false
  }
  control_center_manifest = [pscustomobject]@{
    path = $controlCenterManifestPath
    check = Test-ArtifactFresh -Path $controlCenterManifestPath -MaxAgeHours (24 * 365 * 10)
    required = $false
    component = if ($controlCenterManifest) { $controlCenterManifest.component } else { $null }
    server_port = if ($controlCenterManifest -and $controlCenterManifest.primary_server) { $controlCenterManifest.primary_server.port } else { $null }
  }
}

$requiredChecks = @(
  $artifacts.system_map.check,
  $artifacts.state_engine.check,
  $artifacts.observability.check,
  $artifacts.dev_agent_status.check,
  $artifacts.verify.check
)

$optionalMissing = @(
  if (-not $artifacts.system_map_feed.check.exists) { "system_map_feed" }
  if (-not $artifacts.agent_registry.check.exists) { "agent_registry" }
  if (-not $artifacts.release_gate.check.exists) { "release_gate" }
  if (-not $artifacts.control_menu.check.exists) { "control_menu" }
  if (-not $artifacts.bootstrap_runner.check.exists) { "bootstrap_runner" }
  if (-not $artifacts.control_center_manifest.check.exists) { "control_center_manifest" }
)

$status = if (@($requiredChecks | Where-Object { -not $_.exists }).Count -gt 0) {
  "degraded"
} elseif (@($requiredChecks | Where-Object { -not $_.fresh }).Count -gt 0) {
  "stale"
} else {
  "ok"
}

$payload = [pscustomobject]@{
  schema_version = "1.0.0"
  run_id = $runId
  updated_at_utc = (Get-Date).ToUniversalTime().ToString("o")
  workspace = $Workspace
  status = $status
  coverage_reduced = @($optionalMissing).Count -gt 0
  summary = [pscustomobject]@{
    system_map_modules = $artifacts.system_map.module_count
    system_map_dependencies = $artifacts.system_map.dependency_count
    registry_total_agents = $artifacts.agent_registry.total_agents
    state_overall_status = $artifacts.state_engine.overall_status
    observability_last_run_id = $artifacts.observability.last_run_id
    control_center_component = $artifacts.control_center_manifest.component
    optional_missing = $optionalMissing
  }
  artifacts = $artifacts
}

Write-JsonFile -Path $statusPath -Payload $payload -Depth 20
Write-JsonFile -Path $latestPath -Payload ([pscustomobject]@{
  updated_at_utc = $payload.updated_at_utc
  current_status = $statusPath
  last_run_id = $runId
  status = $status
}) -Depth 10
Add-Content -LiteralPath $historyPath -Value ($payload | ConvertTo-Json -Depth 20 -Compress)

$payload | ConvertTo-Json -Depth 20
exit 0
