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

$Workspace = Resolve-WorkspaceRoot -RequestedRoot $Workspace
$prepPath = Join-Path $Workspace "01_CORE\dev_agent\data\commit_prep.json"
$planJsonPath = Join-Path $Workspace "01_CORE\dev_agent\data\commit_plan.json"
$planMdPath = Join-Path $Workspace "01_CORE\dev_agent\data\commit_plan.md"
$prep = Read-JsonFile -Path $prepPath
if (-not $prep) {
  throw "Missing commit prep report: $prepPath"
}

$branchName = "chore/dev-agent-foundation"
$commitMessage = "dev-agent: add foundation control, verify, and daily ops"

$payload = [pscustomobject]@{
  schema_version = "1.0.0"
  updated_at_utc = (Get-Date).ToUniversalTime().ToString("o")
  workspace = $Workspace
  branch_name = $branchName
  commit_message = $commitMessage
  include = $prep.recommended_commit.include
  defer_generated = $prep.recommended_commit.defer_generated
}

$md = @(
  "# VO3LK3R Commit Plan",
  "",
  "- branch_name: $branchName",
  "- commit_message: $commitMessage",
  "",
  "## Fuer den ersten Commit",
  ""
)
$md += @($payload.include | ForEach-Object { "- $_" })
$md += ""
$md += "## Spaeter getrennt pruefen"
$md += ""
$md += @($payload.defer_generated | ForEach-Object { "- $_" })
$md += ""

Write-JsonFile -Path $planJsonPath -Payload $payload -Depth 20
Set-Content -LiteralPath $planMdPath -Encoding UTF8 -Value ($md -join "`n")

$payload | ConvertTo-Json -Depth 20
exit 0
