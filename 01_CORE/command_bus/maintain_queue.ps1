[CmdletBinding()]
param(
  [string]$Workspace = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path,
  [switch]$ApplyBackfill,
  [switch]$NormalizeVerification
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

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
  param([string]$Path, $Payload, [int]$Depth = 30)
  $parent = Split-Path -Parent $Path
  if (-not (Test-Path -LiteralPath $parent)) {
    New-Item -ItemType Directory -Force -Path $parent | Out-Null
  }
  $Payload | ConvertTo-Json -Depth $Depth | Set-Content -LiteralPath $Path -Encoding UTF8
}

function Resolve-ReportRoot {
  param([string]$Root, [object[]]$Preference)
  foreach ($candidate in $Preference) {
    $abs = Join-Path $Root $candidate
    $parent = Split-Path -Parent $abs
    $parentExists = Test-Path -LiteralPath $parent -PathType Container
    $absExists = Test-Path -LiteralPath $abs -PathType Container
    if ($parentExists -or $absExists) {
      return $abs
    }
  }
  return (Join-Path $Root "output\task_logs\command_bus_hygiene")
}

function Get-PropertyValue {
  param($Object, [string]$Name, $Default = $null)
  if ($null -eq $Object) { return $Default }
  $prop = $Object.PSObject.Properties[$Name]
  if ($null -eq $prop) { return $Default }
  return $prop.Value
}

if (-not (Test-Path -LiteralPath $Workspace -PathType Container)) {
  throw "Workspace missing: $Workspace"
}

$configPath = Join-Path $Workspace "config\system\command_bus.yaml"
$config = Read-JsonFile -Path $configPath
if ($null -eq $config) {
  # YAML is JSON-compatible here, but ConvertFrom-Json cannot read it. Fall back to raw parsing via pwsh-friendly regex-free assumptions.
  $rawConfig = Get-Content -LiteralPath $configPath -Raw
  $reportPreference = @("04_OUTPUT/output/task_logs/command_bus_hygiene", "output/task_logs/command_bus_hygiene")
  $retainRecentEntries = 50
  $archiveMinAgeDays = 7
} else {
  $reportPreference = @(Get-PropertyValue -Object (Get-PropertyValue -Object $config -Name "hygiene" -Default ([pscustomobject]@{})) -Name "report_root_preference" -Default @("04_OUTPUT/output/task_logs/command_bus_hygiene", "output/task_logs/command_bus_hygiene"))
  $retainRecentEntries = [int](Get-PropertyValue -Object (Get-PropertyValue -Object $config -Name "hygiene" -Default ([pscustomobject]@{})) -Name "retain_recent_entries" -Default 50)
  $archiveMinAgeDays = [int](Get-PropertyValue -Object (Get-PropertyValue -Object $config -Name "hygiene" -Default ([pscustomobject]@{})) -Name "archive_candidate_min_age_days" -Default 7)
}

$queuePath = Join-Path $Workspace "01_CORE\command_bus\data\current_queue.json"
$historyPath = Join-Path $Workspace "01_CORE\command_bus\data\command_history.jsonl"
$latestPath = Join-Path $Workspace "01_CORE\command_bus\data\latest.json"
$queue = Read-JsonFile -Path $queuePath
if ($null -eq $queue) {
  throw "Missing queue file: $queuePath"
}

$entries = @()
if ($queue.entries) {
  $entries = @($queue.entries)
}

$reportRoot = Resolve-ReportRoot -Root $Workspace -Preference $reportPreference
$runStamp = (Get-Date).ToUniversalTime().ToString("yyyyMMdd_HHmmss")
$runDir = Join-Path $reportRoot ("command_bus_hygiene_" + $runStamp)
New-Item -ItemType Directory -Force -Path $runDir | Out-Null

$legacyEntries = @()
$archiveCandidates = @()
$backfilledIds = @()
$normalizationCandidates = @()
$normalizedIds = @()
$nowUtc = (Get-Date).ToUniversalTime()

foreach ($entry in $entries) {
  $hasVerification = $null -ne $entry.PSObject.Properties["verification"]
  if (-not $hasVerification) {
    $legacyEntries += $entry
    if ($ApplyBackfill) {
      $entry | Add-Member -NotePropertyName verification -NotePropertyValue ([pscustomobject]@{
        mode = "legacy_unknown"
        status = "legacy_unverified"
        checks = @()
        summary_path = $null
        event_log_path = $null
        approval_request_path = $null
      }) -Force
      $backfilledIds += $entry.request_id
    }
  }
  elseif ($entry.verification) {
    $checks = @()
    if ($entry.verification.PSObject.Properties["checks"]) {
      $checks = @($entry.verification.checks)
    }

    $deprecatedChecks = @($checks | Where-Object { $_.name -eq "summary_exists" })
    if ($deprecatedChecks.Count -gt 0) {
      $normalizationCandidates += [pscustomobject]@{
        request_id = $entry.request_id
        deprecated_checks = @($deprecatedChecks | ForEach-Object { $_.name })
        verification_status = $entry.verification.status
      }

      if ($NormalizeVerification) {
        $filteredChecks = @($checks | Where-Object { $_.name -ne "summary_exists" })
        $normalizedStatus = $entry.verification.status
        if (@($filteredChecks).Count -gt 0) {
          $allChecksOk = @($filteredChecks | Where-Object { -not $_.ok }).Count -eq 0
          $normalizedStatus = if ($allChecksOk) { "verified" } else { "verification_failed" }
        }
        $entry.verification = [pscustomobject]@{
          mode = $entry.verification.mode
          status = $normalizedStatus
          checks = $filteredChecks
          summary_path = (Get-PropertyValue -Object $entry.verification -Name "summary_path")
          event_log_path = (Get-PropertyValue -Object $entry.verification -Name "event_log_path")
          approval_request_path = (Get-PropertyValue -Object $entry.verification -Name "approval_request_path")
        }
        $normalizedIds += $entry.request_id
      }
    }
  }

  $updatedAt = Get-PropertyValue -Object $entry -Name "updated_at_utc"
  if ($updatedAt) {
    try {
      $updatedUtc = ([datetime]$updatedAt).ToUniversalTime()
      $ageDays = ($nowUtc - $updatedUtc).TotalDays
      if ($ageDays -ge $archiveMinAgeDays -and $entry.status -in @("completed", "blocked", "approval_required", "failed")) {
        $archiveCandidates += [pscustomobject]@{
          request_id = $entry.request_id
          status = $entry.status
          updated_at_utc = $updatedAt
          age_days = [math]::Round($ageDays, 2)
        }
      }
    } catch {
      # ignore malformed timestamps in hygiene reporting
    }
  }
}

if (($ApplyBackfill -and $backfilledIds.Count -gt 0) -or ($NormalizeVerification -and $normalizedIds.Count -gt 0)) {
  $queue.updated_at_utc = (Get-Date).ToUniversalTime().ToString("o")
  Write-JsonFile -Path $queuePath -Payload $queue -Depth 40
}

$summary = [pscustomobject]@{
  generated_at_utc = (Get-Date).ToUniversalTime().ToString("o")
  workspace = $Workspace
  queue_file = $queuePath
  history_file = $historyPath
  latest_file = $latestPath
  total_entries = @($entries).Count
  retain_recent_entries = $retainRecentEntries
  archive_candidate_min_age_days = $archiveMinAgeDays
  legacy_entry_count = @($legacyEntries).Count
  archive_candidate_count = @($archiveCandidates).Count
  normalization_candidate_count = @($normalizationCandidates).Count
  backfill_applied = [bool]$ApplyBackfill
  normalization_applied = [bool]$NormalizeVerification
  backfilled_request_ids = @($backfilledIds)
  normalized_request_ids = @($normalizedIds)
}

$legacyReport = @($legacyEntries | ForEach-Object {
  [pscustomobject]@{
    request_id = $_.request_id
    status = $_.status
    mode = $_.mode
    updated_at_utc = (Get-PropertyValue -Object $_ -Name "updated_at_utc")
    requested_by = (Get-PropertyValue -Object $_ -Name "requested_by")
  }
})

$summaryPath = Join-Path $runDir "summary.json"
$legacyPath = Join-Path $runDir "legacy_entries.json"
$archivePath = Join-Path $runDir "archive_candidates.json"
$normalizationPath = Join-Path $runDir "verification_normalization_candidates.json"
$markdownPath = Join-Path $runDir "summary.md"

Write-JsonFile -Path $summaryPath -Payload $summary -Depth 20
Write-JsonFile -Path $legacyPath -Payload $legacyReport -Depth 20
Write-JsonFile -Path $archivePath -Payload $archiveCandidates -Depth 20
Write-JsonFile -Path $normalizationPath -Payload $normalizationCandidates -Depth 20

@(
  "# VO3LK3R Command Bus Hygiene",
  "",
  "- Generated (UTC): $($summary.generated_at_utc)",
  "- Workspace: $Workspace",
  "- Queue File: $queuePath",
  "- Total Entries: $($summary.total_entries)",
  "- Legacy Entries: $($summary.legacy_entry_count)",
  "- Archive Candidates: $($summary.archive_candidate_count)",
  "- Verification Normalization Candidates: $($summary.normalization_candidate_count)",
  "- Backfill Applied: $($summary.backfill_applied)",
  "- Verification Normalization Applied: $($summary.normalization_applied)",
  "",
  "## Notes",
  "- This run is non-destructive.",
  "- Archive candidates are report-only.",
  "- Queue history is not deleted or compacted by this script.",
  "- Verification normalization only removes deprecated transitional checks and recomputes verification status."
) | Set-Content -LiteralPath $markdownPath -Encoding UTF8

[pscustomobject]@{
  run_dir = $runDir
  summary = $summaryPath
  legacy_entries = $legacyPath
  archive_candidates = $archivePath
  verification_normalization_candidates = $normalizationPath
  markdown = $markdownPath
  backfill_applied = [bool]$ApplyBackfill
  backfilled_request_ids = @($backfilledIds)
  normalization_applied = [bool]$NormalizeVerification
  normalized_request_ids = @($normalizedIds)
} | ConvertTo-Json -Depth 20
