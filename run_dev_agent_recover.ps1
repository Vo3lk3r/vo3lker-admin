[CmdletBinding()]
param(
  [string]$Workspace = "",
  [switch]$ForceFull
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

function Invoke-Step {
  param(
    [string]$WorkspaceRoot,
    [string]$Id,
    [string]$ScriptRelativePath,
    [string[]]$Arguments = @(),
    [switch]$SkipWorkspaceArgument
  )

  $scriptPath = Join-Path $WorkspaceRoot $ScriptRelativePath
  if (-not (Test-Path -LiteralPath $scriptPath -PathType Leaf)) {
    return [pscustomobject]@{
      id = $Id
      script = $scriptPath
      exit_code = 2
      status = "missing"
    }
  }

  $argList = @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File", $scriptPath)
  if (-not $SkipWorkspaceArgument) {
    $argList += @("-Workspace", $WorkspaceRoot)
  }
  if ($Arguments) {
    $argList += $Arguments
  }

  & pwsh @argList | Out-Null
  $exitCode = if ($null -ne $LASTEXITCODE) { [int]$LASTEXITCODE } else { 0 }
  return [pscustomobject]@{
    id = $Id
    script = $scriptPath
    exit_code = $exitCode
    status = if ($exitCode -eq 0) { "ok" } else { "warn" }
  }
}

$Workspace = Resolve-WorkspaceRoot -RequestedRoot $Workspace
$dataRoot = Join-Path $Workspace "01_CORE\dev_agent\data"
$verifyPath = Join-Path $dataRoot "verify_report.json"
$verify = Read-JsonFile -Path $verifyPath

$stepMap = @{
  system_map = [pscustomobject]@{ script = "05_SCRIPTS\vo3lkr_map.ps1"; args = @(); skip_workspace = $false }
  agent_registry = [pscustomobject]@{ script = "run_agent_registry.ps1"; args = @(); skip_workspace = $false }
  state_engine = [pscustomobject]@{ script = "run_state_engine.ps1"; args = @(); skip_workspace = $false }
  observability = [pscustomobject]@{ script = "run_observability.ps1"; args = @(); skip_workspace = $false }
  dev_agent_status = [pscustomobject]@{ script = "run_dev_agent_status.ps1"; args = @(); skip_workspace = $false }
  control_center_manifest = [pscustomobject]@{ script = "run_control_center_manifest.ps1"; args = @(); skip_workspace = $false }
  bootstrap_runner = [pscustomobject]@{ script = "run_dev_agent_bootstrap.ps1"; args = @(); skip_workspace = $false }
  healthcheck = [pscustomobject]@{ script = "run_healthcheck_hardened.ps1"; args = @(); skip_workspace = $true }
  dashboard_stop = [pscustomobject]@{ script = "01_CORE\monitoring\scripts\stop_dashboard.ps1"; args = @(); skip_workspace = $true }
  dashboard_start = [pscustomobject]@{ script = "01_CORE\monitoring\scripts\start_dashboard.ps1"; args = @(); skip_workspace = $true }
  dashboard_probe = [pscustomobject]@{ script = "run_control_center_http_probe.ps1"; args = @(); skip_workspace = $true }
}

$selectedSteps = New-Object System.Collections.Generic.List[string]
if ($ForceFull) {
  foreach ($name in @("system_map", "agent_registry", "state_engine", "observability", "control_center_manifest", "healthcheck", "dashboard_stop", "dashboard_start", "dashboard_probe", "dev_agent_status")) {
    $selectedSteps.Add($name) | Out-Null
  }
} elseif ($verify -and $verify.checks) {
  foreach ($check in @($verify.checks | Where-Object { $_.status -ne "pass" })) {
    if ($stepMap.ContainsKey($check.name) -and -not $selectedSteps.Contains($check.name)) {
      $selectedSteps.Add($check.name) | Out-Null
    }
  }
}

if ($selectedSteps.Count -eq 0) {
  $selectedSteps.Add("control_center_manifest") | Out-Null
}

if (-not $selectedSteps.Contains("healthcheck")) {
  $selectedSteps.Add("healthcheck") | Out-Null
}
if (-not $selectedSteps.Contains("dashboard_probe")) {
  $selectedSteps.Add("dashboard_probe") | Out-Null
}

$results = New-Object System.Collections.Generic.List[object]
foreach ($step in $selectedSteps) {
  $definition = $stepMap[$step]
  $results.Add((Invoke-Step -WorkspaceRoot $Workspace -Id $step -ScriptRelativePath $definition.script -Arguments $definition.args -SkipWorkspaceArgument:$definition.skip_workspace)) | Out-Null
}

$verifyResult = Invoke-Step -WorkspaceRoot $Workspace -Id "verify" -ScriptRelativePath "run_dev_agent_verify.ps1"
$results.Add($verifyResult) | Out-Null
$statusResult = Invoke-Step -WorkspaceRoot $Workspace -Id "status" -ScriptRelativePath "run_dev_agent_status.ps1"
$results.Add($statusResult) | Out-Null

$latestVerify = Read-JsonFile -Path (Join-Path $dataRoot "verify_latest.json")
$overallStatus = if ($latestVerify) { [string]$latestVerify.overall_status } else { "warn" }
$jsonPath = Join-Path $dataRoot "recovery_report.json"
$latestPath = Join-Path $dataRoot "recovery_latest.json"
$payload = [pscustomobject]@{
  schema_version = "1.0.0"
  updated_at_utc = (Get-Date).ToUniversalTime().ToString("o")
  workspace = $Workspace
  selected_steps = @($selectedSteps)
  steps = $results
  verify_overall_status = $overallStatus
  overall_status = if ($overallStatus -eq "pass") { "ok" } else { $overallStatus }
}

Write-JsonFile -Path $jsonPath -Payload $payload -Depth 20
Write-JsonFile -Path $latestPath -Payload $payload -Depth 20
$payload | ConvertTo-Json -Depth 20
if ($overallStatus -eq "fail") { exit 2 }
if ($overallStatus -eq "warn") { exit 1 }
exit 0
