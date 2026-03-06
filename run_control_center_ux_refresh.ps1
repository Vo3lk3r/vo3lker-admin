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

function Invoke-Step {
  param(
    [string]$Label,
    [string]$FilePath = "",
    [string[]]$Args = @(),
    [string]$Command = ""
  )

  if (-not [string]::IsNullOrWhiteSpace($Command)) {
    $output = & pwsh -NoProfile -ExecutionPolicy Bypass -Command $Command 2>&1
  } else {
    $output = & pwsh -NoProfile -ExecutionPolicy Bypass -File $FilePath @Args 2>&1
  }
  $exitCode = if ($null -ne $LASTEXITCODE) { [int]$LASTEXITCODE } else { 0 }
  [pscustomobject]@{
    label = $Label
    script = if (-not [string]::IsNullOrWhiteSpace($Command)) { $Command } else { $FilePath }
    exit_code = $exitCode
    ok = ($exitCode -eq 0)
    output = @($output | ForEach-Object { $_.ToString() })
  }
}

$Workspace = Resolve-WorkspaceRoot -RequestedRoot $Workspace
$controlMenuPath = Join-Path $Workspace "run_control_menu.ps1"
$controlMenuCommand = "& '$controlMenuPath' -Workspace '$Workspace' -Shortcut 'f' -Json"
$steps = @(
  [pscustomobject]@{ Label = "control_center_refresh"; File = (Join-Path $Workspace "run_control_center_refresh.ps1"); Args = @("-Workspace", $Workspace, "-Json"); Command = "" },
  [pscustomobject]@{ Label = "control_menu_refresh"; File = ""; Args = @(); Command = $controlMenuCommand }
)

$results = foreach ($step in $steps) {
  Invoke-Step -Label $step.Label -FilePath $step.File -Args $step.Args -Command $step.Command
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
