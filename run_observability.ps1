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

$scriptPath = Join-Path $Workspace "01_CORE\observability\sync_observability.ps1"
$latestPath = Join-Path $Workspace "01_CORE\observability\data\latest.json"
if (-not (Test-Path -LiteralPath $scriptPath -PathType Leaf)) {
  throw "Missing observability sync script: $scriptPath"
}

Push-Location $Workspace
try {
  & pwsh -NoProfile -ExecutionPolicy Bypass -File $scriptPath -Workspace $Workspace
  $exitCode = $LASTEXITCODE
  if (Test-Path -LiteralPath $latestPath -PathType Leaf) {
    try {
      $latest = Get-Content -LiteralPath $latestPath -Raw | ConvertFrom-Json -Depth 20
      if ($null -ne $latest) {
        [pscustomobject]@{
          updated_at_utc = $latest.updated_at_utc
          last_run_id = $latest.last_run_id
          latest_report = $latest.latest_report
          latest_summary = $latest.latest_summary
        } | ConvertTo-Json -Depth 5
      }
    } catch {
      Write-Warning ("Observability sync completed, but latest pointer could not be read: {0}" -f $_.Exception.Message)
    }
  }
  exit $exitCode
} finally {
  Pop-Location
}
