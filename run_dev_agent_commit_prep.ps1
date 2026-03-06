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

function Write-JsonFile {
  param([string]$Path, $Payload, [int]$Depth = 20)
  $parent = Split-Path -Parent $Path
  if (-not (Test-Path -LiteralPath $parent)) {
    New-Item -ItemType Directory -Force -Path $parent | Out-Null
  }
  $Payload | ConvertTo-Json -Depth $Depth | Set-Content -LiteralPath $Path -Encoding UTF8
}

function Get-Category {
  param([string]$Path)

  if ($Path -match '^01_CORE/agent_registry/data/' -or $Path -eq '01_CORE/strategy/system_map_feed.json' -or $Path -eq '01_CORE/monitoring/system_status.json') {
    return "generated"
  }
  if ($Path -match '^docs/' -or $Path -eq 'README.md' -or $Path -match '^01_CORE/dev_agent/') {
    return "docs"
  }
  return "source"
}

$Workspace = Resolve-WorkspaceRoot -RequestedRoot $Workspace
$dataRoot = Join-Path $Workspace "01_CORE\dev_agent\data"
$reportJsonPath = Join-Path $dataRoot "commit_prep.json"
$reportMdPath = Join-Path $dataRoot "commit_prep.md"

Push-Location $Workspace
try {
  $statusLines = @(git status --short)
} finally {
  Pop-Location
}

$rows = New-Object System.Collections.Generic.List[object]
foreach ($line in $statusLines) {
  if ([string]::IsNullOrWhiteSpace($line)) { continue }
  $normalized = $line.Replace('\', '/')
  $path = $normalized.Substring(3).Trim()
  $rows.Add([pscustomobject]@{
    git_status = $normalized.Substring(0, 2)
    path = $path
    category = Get-Category -Path $path
  }) | Out-Null
}

$allRows = @($rows.ToArray())
$recommendedCore = @($allRows | Where-Object { $_.category -in @("source", "docs") })
$generated = @($allRows | Where-Object { $_.category -eq "generated" })

$payload = [pscustomobject]@{
  schema_version = "1.0.0"
  updated_at_utc = (Get-Date).ToUniversalTime().ToString("o")
  workspace = $Workspace
  counts = [pscustomobject]@{
    total = @($allRows).Count
    source = @($allRows | Where-Object { $_.category -eq "source" }).Count
    docs = @($allRows | Where-Object { $_.category -eq "docs" }).Count
    generated = @($generated).Count
  }
  recommended_commit = [pscustomobject]@{
    scope = "dev-agent-foundation"
    include = @($recommendedCore | ForEach-Object { $_.path })
    defer_generated = @($generated | ForEach-Object { $_.path })
  }
  changes = $allRows
}

$md = @(
  "# VO3LK3R Commit Prep",
  "",
  "- updated_at_utc: $($payload.updated_at_utc)",
  "- total_changes: $($payload.counts.total)",
  "- source_changes: $($payload.counts.source)",
  "- docs_changes: $($payload.counts.docs)",
  "- generated_changes: $($payload.counts.generated)",
  "",
  "## Empfohlener sicherer Commit",
  "",
  "- scope: dev-agent-foundation",
  "- zuerst aufnehmen: Source- und Doku-Aenderungen",
  "- spaeter getrennt pruefen: generierte Artefakte",
  "",
  "## Sofort geeignet",
  ""
)
$md += @($recommendedCore | ForEach-Object { "- $($_.path)" })
$md += ""
$md += "## Spaeter getrennt pruefen"
$md += ""
$md += @($generated | ForEach-Object { "- $($_.path)" })
$md += ""

Write-JsonFile -Path $reportJsonPath -Payload $payload -Depth 20
Set-Content -LiteralPath $reportMdPath -Encoding UTF8 -Value ($md -join "`n")

$payload | ConvertTo-Json -Depth 20
exit 0
