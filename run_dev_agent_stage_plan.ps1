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
$planPath = Join-Path $Workspace "01_CORE\dev_agent\data\commit_plan.json"
$outPath = Join-Path $Workspace "01_CORE\dev_agent\data\stage_plan.ps1"
$plan = Read-JsonFile -Path $planPath
if (-not $plan) {
  throw "Missing commit plan: $planPath"
}

$lines = @(
  "[CmdletBinding()]",
  "param()",
  "",
  '$ErrorActionPreference = "Stop"',
  '$root = "' + $Workspace + '"',
  'Push-Location $root',
  "try {"
)

foreach ($path in @($plan.include)) {
  $escaped = $path.Replace("'", "''")
  $lines += "  git add -- '$escaped'"
}

$lines += "} finally {"
$lines += "  Pop-Location"
$lines += "}"
$lines += ""
$lines += 'Write-Host "Stage-Plan vorbereitet. Es wurde nichts automatisch committed."'

Set-Content -LiteralPath $outPath -Encoding UTF8 -Value ($lines -join "`n")

[pscustomobject]@{
  workspace = $Workspace
  stage_plan = $outPath
  include_count = @($plan.include).Count
} | ConvertTo-Json -Depth 10

exit 0
