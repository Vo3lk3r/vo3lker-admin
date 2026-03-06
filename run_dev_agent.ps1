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

$Workspace = Resolve-WorkspaceRoot -RequestedRoot $Workspace
$steps = @(
  "run_dev_agent_bootstrap.ps1",
  "run_dev_agent_verify.ps1",
  "run_dev_agent_status.ps1"
)

Push-Location $Workspace
try {
  foreach ($step in $steps) {
    $scriptPath = Join-Path $Workspace $step
    & pwsh -NoProfile -ExecutionPolicy Bypass -File $scriptPath -Workspace $Workspace
    if ($LASTEXITCODE -gt 1) {
      throw "Dev-Agent Lauf fehlgeschlagen: $scriptPath exit_code=$LASTEXITCODE"
    }
  }
} finally {
  Pop-Location
}

exit 0
