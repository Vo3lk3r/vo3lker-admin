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

$Workspace = Resolve-WorkspaceRoot -RequestedRoot $Workspace

$steps = @(
  [pscustomobject]@{ id = "system_map"; script = "05_SCRIPTS\vo3lkr_map.ps1"; args = @() },
  [pscustomobject]@{ id = "agent_registry"; script = "run_agent_registry.ps1"; args = @() },
  [pscustomobject]@{ id = "state_engine"; script = "run_state_engine.ps1"; args = @() },
  [pscustomobject]@{ id = "observability"; script = "run_observability.ps1"; args = @() },
  [pscustomobject]@{ id = "dev_agent_status"; script = "run_dev_agent_status.ps1"; args = @() }
)

$results = New-Object System.Collections.Generic.List[object]

Push-Location $Workspace
try {
  foreach ($step in $steps) {
    $scriptPath = Join-Path $Workspace $step.script
    if (-not (Test-Path -LiteralPath $scriptPath -PathType Leaf)) {
      throw "Missing bootstrap step: $scriptPath"
    }

    $started = Get-Date
    & pwsh -NoProfile -ExecutionPolicy Bypass -File $scriptPath @($step.args)
    $exitCode = if ($null -ne $LASTEXITCODE) { [int]$LASTEXITCODE } else { 0 }
    $finished = Get-Date

    $results.Add([pscustomobject]@{
      id = $step.id
      script = $scriptPath
      exit_code = $exitCode
      status = if ($exitCode -eq 0) { "ok" } else { "fail" }
      started_at_utc = $started.ToUniversalTime().ToString("o")
      finished_at_utc = $finished.ToUniversalTime().ToString("o")
      duration_ms = [math]::Round(($finished - $started).TotalMilliseconds, 0)
    }) | Out-Null

    if ($exitCode -ne 0) {
      throw "Bootstrap step failed: $($step.id) exit_code=$exitCode"
    }
  }
} finally {
  Pop-Location
}

$statusPath = Join-Path $Workspace "01_CORE\dev_agent\data\latest.json"
$status = Read-JsonFile -Path $statusPath

[pscustomobject]@{
  workspace = $Workspace
  updated_at_utc = (Get-Date).ToUniversalTime().ToString("o")
  status_file = $statusPath
  last_status_run_id = if ($status) { $status.last_run_id } else { $null }
  steps = @($results.ToArray())
} | ConvertTo-Json -Depth 10

exit 0
