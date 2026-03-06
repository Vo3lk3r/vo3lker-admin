[CmdletBinding()]
param(
  [string]$Workspace = "",
  [switch]$Json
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

function Invoke-Step {
  param(
    [string]$Label,
    [string]$ScriptPath,
    [string[]]$Args = @()
  )

  $output = & pwsh -NoProfile -ExecutionPolicy Bypass -File $ScriptPath @Args 2>&1
  $exitCode = if ($null -ne $LASTEXITCODE) { [int]$LASTEXITCODE } else { 0 }
  [pscustomobject]@{
    label = $Label
    script = $ScriptPath
    exit_code = $exitCode
    ok = ($exitCode -eq 0)
    output = @($output | ForEach-Object { $_.ToString() })
  }
}

$Workspace = Resolve-WorkspaceRoot -RequestedRoot $Workspace
$steps = @(
  [pscustomobject]@{ Label = "ensure_dashboard"; Script = (Join-Path $Workspace "01_CORE\monitoring\scripts\ensure_dashboard.ps1"); Args = @() },
  [pscustomobject]@{ Label = "control_center_diagnose"; Script = (Join-Path $Workspace "run_control_center_diagnose.ps1"); Args = @("-Workspace", $Workspace, "-Json") },
  [pscustomobject]@{ Label = "control_center_refresh"; Script = (Join-Path $Workspace "run_control_center_refresh.ps1"); Args = @("-Workspace", $Workspace, "-Json") },
  [pscustomobject]@{ Label = "control_center_ux_refresh"; Script = (Join-Path $Workspace "run_control_center_ux_refresh.ps1"); Args = @("-Workspace", $Workspace, "-Json") }
)

$results = foreach ($step in $steps) {
  Invoke-Step -Label $step.Label -ScriptPath $step.Script -Args $step.Args
}

$overallStatus = if (@($results | Where-Object { -not $_.ok }).Count -gt 0) { "warn" } else { "ok" }
$payload = [pscustomobject]@{
  updated_at_utc = (Get-Date).ToUniversalTime().ToString("o")
  workspace = $Workspace
  overall_status = $overallStatus
  steps = $results
}

if ($Json) {
  $payload | ConvertTo-Json -Depth 20
} else {
  foreach ($result in $results) {
    $state = if ($result.ok) { "ok" } else { "warn" }
    Write-Host ("[{0}] {1}" -f $state.ToUpperInvariant(), $result.label)
  }
  Write-Host ("overall_status={0}" -f $overallStatus)
}

if ($overallStatus -eq "warn") { exit 1 }
exit 0
