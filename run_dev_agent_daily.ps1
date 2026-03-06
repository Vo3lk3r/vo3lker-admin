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

function Copy-ArtifactIfPresent {
  param(
    [string]$SourcePath,
    [string]$DestinationPath
  )
  if (Test-Path -LiteralPath $SourcePath -PathType Leaf) {
    Copy-Item -LiteralPath $SourcePath -Destination $DestinationPath -Force
  }
}

$Workspace = Resolve-WorkspaceRoot -RequestedRoot $Workspace
$runId = "daily_" + (Get-Date).ToUniversalTime().ToString("yyyyMMdd_HHmmss")
$runRoot = Join-Path $Workspace ("04_OUTPUT\output\dev_agent\daily_runs\" + $runId)
New-Item -ItemType Directory -Force -Path $runRoot | Out-Null

Push-Location $Workspace
try {
  & cmd /c .\run_dev_agent.cmd
  $exitCode = if ($null -ne $LASTEXITCODE) { [int]$LASTEXITCODE } else { 0 }
} finally {
  Pop-Location
}

if ($exitCode -gt 1) {
  throw "Daily dev-agent run failed with exit code $exitCode"
}

$latestStatus = Read-JsonFile -Path (Join-Path $Workspace "01_CORE\dev_agent\data\latest.json")
$verifyLatest = Read-JsonFile -Path (Join-Path $Workspace "01_CORE\dev_agent\data\verify_latest.json")
$observabilityLatest = Read-JsonFile -Path (Join-Path $Workspace "01_CORE\observability\data\latest.json")

$manifest = [pscustomobject]@{
  schema_version = "1.0.0"
  run_id = $runId
  updated_at_utc = (Get-Date).ToUniversalTime().ToString("o")
  workspace = $Workspace
  exit_code = $exitCode
  pointers = [pscustomobject]@{
    dev_agent_latest = Join-Path $Workspace "01_CORE\dev_agent\data\latest.json"
    verify_latest = Join-Path $Workspace "01_CORE\dev_agent\data\verify_latest.json"
    observability_latest = Join-Path $Workspace "01_CORE\observability\data\latest.json"
  }
  status = $latestStatus
  verify = $verifyLatest
  observability = $observabilityLatest
}

$summary = @(
  "# VO3LK3R Daily Dev-Agent Run",
  "",
  "- run_id: $runId",
  "- updated_at_utc: $($manifest.updated_at_utc)",
  "- exit_code: $exitCode",
  "- dev_agent_status: $(if ($latestStatus) { $latestStatus.status } else { 'unknown' })",
  "- verify_status: $(if ($verifyLatest) { $verifyLatest.overall_status } else { 'unknown' })",
  "- observability_run: $(if ($observabilityLatest) { $observabilityLatest.last_run_id } else { 'unknown' })",
  ""
)

Write-JsonFile -Path (Join-Path $runRoot "manifest.json") -Payload $manifest -Depth 20
Set-Content -LiteralPath (Join-Path $runRoot "summary.md") -Encoding UTF8 -Value ($summary -join "`n")
Copy-ArtifactIfPresent -SourcePath (Join-Path $Workspace "01_CORE\dev_agent\data\verify_report.md") -DestinationPath (Join-Path $runRoot "verify_report.md")
Copy-ArtifactIfPresent -SourcePath (Join-Path $Workspace "01_CORE\dev_agent\data\verify_report.json") -DestinationPath (Join-Path $runRoot "verify_report.json")
Copy-ArtifactIfPresent -SourcePath (Join-Path $Workspace "01_CORE\dev_agent\data\dev_agent_status.json") -DestinationPath (Join-Path $runRoot "dev_agent_status.json")
Copy-ArtifactIfPresent -SourcePath (Join-Path $Workspace "01_CORE\dev_agent\data\commit_prep.md") -DestinationPath (Join-Path $runRoot "commit_prep.md")
Copy-ArtifactIfPresent -SourcePath (Join-Path $Workspace "01_CORE\dev_agent\data\commit_prep.json") -DestinationPath (Join-Path $runRoot "commit_prep.json")
Copy-ArtifactIfPresent -SourcePath (Join-Path $Workspace "01_CORE\dev_agent\data\commit_plan.md") -DestinationPath (Join-Path $runRoot "commit_plan.md")
Copy-ArtifactIfPresent -SourcePath (Join-Path $Workspace "01_CORE\dev_agent\data\commit_plan.json") -DestinationPath (Join-Path $runRoot "commit_plan.json")

[pscustomobject]@{
  run_root = $runRoot
  manifest = Join-Path $runRoot "manifest.json"
  summary = Join-Path $runRoot "summary.md"
  exit_code = $exitCode
} | ConvertTo-Json -Depth 10

exit $exitCode
