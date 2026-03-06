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
    [string]$ScriptRelativePath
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

  & pwsh -NoProfile -ExecutionPolicy Bypass -File $scriptPath -Workspace $WorkspaceRoot | Out-Null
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
  system_map = "05_SCRIPTS\vo3lkr_map.ps1"
  agent_registry = "run_agent_registry.ps1"
  state_engine = "run_state_engine.ps1"
  observability = "run_observability.ps1"
  dev_agent_status = "run_dev_agent_status.ps1"
  control_center_manifest = "run_control_center_manifest.ps1"
  bootstrap_runner = "run_dev_agent_bootstrap.ps1"
}

$selectedSteps = New-Object System.Collections.Generic.List[string]
if ($ForceFull) {
  foreach ($name in @("system_map", "agent_registry", "state_engine", "observability", "control_center_manifest", "dev_agent_status")) {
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

$results = New-Object System.Collections.Generic.List[object]
foreach ($step in $selectedSteps) {
  $results.Add((Invoke-Step -WorkspaceRoot $Workspace -Id $step -ScriptRelativePath $stepMap[$step])) | Out-Null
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
