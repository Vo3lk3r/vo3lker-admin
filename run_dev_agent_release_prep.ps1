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
$dataRoot = Join-Path $Workspace "01_CORE\dev_agent\data"
$commitPlan = Read-JsonFile -Path (Join-Path $dataRoot "commit_plan.json")
$verifyLatest = Read-JsonFile -Path (Join-Path $dataRoot "verify_latest.json")
$statusLatest = Read-JsonFile -Path (Join-Path $dataRoot "latest.json")
$reportJson = Join-Path $dataRoot "release_prep.json"
$reportMd = Join-Path $dataRoot "release_prep.md"

$payload = [pscustomobject]@{
  schema_version = "1.0.0"
  updated_at_utc = (Get-Date).ToUniversalTime().ToString("o")
  workspace = $Workspace
  branch_name = if ($commitPlan) { $commitPlan.branch_name } else { $null }
  commit_message = if ($commitPlan) { $commitPlan.commit_message } else { $null }
  verify_status = if ($verifyLatest) { $verifyLatest.overall_status } else { "unknown" }
  dev_agent_status = if ($statusLatest) { $statusLatest.status } else { "unknown" }
  next_steps = @(
    "1. Branch anlegen oder wechseln: git checkout -b " + $(if ($commitPlan) { $commitPlan.branch_name } else { "<branch>" }),
    "2. Freigegebene Dateien stagen: .\\run_dev_agent_stage_apply.ps1",
    "3. Commit erstellen: git commit -m """ + $(if ($commitPlan) { $commitPlan.commit_message } else { "<message>" }) + """"
  )
}

$md = @(
  "# VO3LK3R Release Prep",
  "",
  "- branch_name: $($payload.branch_name)",
  "- commit_message: $($payload.commit_message)",
  "- verify_status: $($payload.verify_status)",
  "- dev_agent_status: $($payload.dev_agent_status)",
  "",
  "## Naechste Schritte",
  ""
)
$md += @($payload.next_steps | ForEach-Object { "- $_" })
$md += ""

Write-JsonFile -Path $reportJson -Payload $payload -Depth 20
Set-Content -LiteralPath $reportMd -Encoding UTF8 -Value ($md -join "`n")

$payload | ConvertTo-Json -Depth 20
exit 0
