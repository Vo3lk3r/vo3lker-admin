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
$releaseGateLatest = Read-JsonFile -Path (Join-Path $dataRoot "release_gate_latest.json")
$reportJson = Join-Path $dataRoot "release_prep.json"
$reportMd = Join-Path $dataRoot "release_prep.md"

$releaseGateStatus = if ($releaseGateLatest) { [string]$releaseGateLatest.status } else { "unknown" }
$releaseGateNextAction = if ($releaseGateLatest -and $releaseGateLatest.next_action) { [string]$releaseGateLatest.next_action } else { "Run .\\run_dev_agent_release_gate.ps1 before final staging or release preparation." }
$branchName = if ($commitPlan) { $commitPlan.branch_name } else { "<branch>" }
$commitMessage = if ($commitPlan) { $commitPlan.commit_message } else { "<message>" }
$nextSteps = New-Object System.Collections.Generic.List[string]

if ($releaseGateStatus -eq "BLOCK") {
  $nextSteps.Add("1. Release gate block aufloesen: $releaseGateNextAction") | Out-Null
  $nextSteps.Add("2. Danach .\\run_dev_agent_release_gate.ps1 erneut ausfuehren.") | Out-Null
  $nextSteps.Add("3. Erst nach erfolgreichem Gate Branch/Commit vorbereiten.") | Out-Null
} else {
  if ($releaseGateStatus -eq "WARN") {
    $nextSteps.Add("1. Gate-Warnungen bewusst bewerten: $releaseGateNextAction") | Out-Null
  } else {
    $nextSteps.Add("1. Branch anlegen oder wechseln: git checkout -b $branchName") | Out-Null
  }
  if ($releaseGateStatus -eq "PASS") {
    $nextSteps.Add("2. Freigegebene Dateien stagen: .\\run_dev_agent_stage_apply.ps1") | Out-Null
    $nextSteps.Add("3. Commit erstellen: git commit -m ""$commitMessage""") | Out-Null
  } else {
    $nextSteps.Add("2. Branch anlegen oder wechseln: git checkout -b $branchName") | Out-Null
    $nextSteps.Add("3. Freigegebene Dateien stagen: .\\run_dev_agent_stage_apply.ps1") | Out-Null
    $nextSteps.Add("4. Commit erstellen: git commit -m ""$commitMessage""") | Out-Null
  }
}

$payload = [pscustomobject]@{
  schema_version = "1.0.0"
  updated_at_utc = (Get-Date).ToUniversalTime().ToString("o")
  workspace = $Workspace
  branch_name = if ($commitPlan) { $commitPlan.branch_name } else { $null }
  commit_message = if ($commitPlan) { $commitPlan.commit_message } else { $null }
  verify_status = if ($verifyLatest) { $verifyLatest.overall_status } else { "unknown" }
  dev_agent_status = if ($statusLatest) { $statusLatest.status } else { "unknown" }
  release_gate_status = $releaseGateStatus
  release_gate_next_action = $releaseGateNextAction
  next_steps = @($nextSteps)
}

$md = @(
  "# VO3LK3R Release Prep",
  "",
  "- branch_name: $($payload.branch_name)",
  "- commit_message: $($payload.commit_message)",
  "- verify_status: $($payload.verify_status)",
  "- dev_agent_status: $($payload.dev_agent_status)",
  "- release_gate_status: $($payload.release_gate_status)",
  "- release_gate_next_action: $($payload.release_gate_next_action)",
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
