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

function Invoke-StatusRefresh {
  param([string]$WorkspaceRoot)

  $scriptPath = Join-Path $WorkspaceRoot "run_dev_agent_status.ps1"
  if (-not (Test-Path -LiteralPath $scriptPath -PathType Leaf)) {
    throw "Missing status refresh script: $scriptPath"
  }

  & pwsh -NoProfile -ExecutionPolicy Bypass -File $scriptPath -Workspace $WorkspaceRoot | Out-Null
  if ($LASTEXITCODE -ne 0) {
    throw "Status refresh failed with exit code $LASTEXITCODE"
  }
}

function Test-Artifact {
  param(
    [string]$Name,
    [string]$Path,
    [int]$MaxAgeHours = 24,
    [scriptblock]$Evaluate = $null
  )

  $exists = Test-Path -LiteralPath $Path -PathType Leaf
  $lastWriteUtc = $null
  $fresh = $false
  $status = "fail"
  $message = "artifact_missing"
  $details = $null

  if ($exists) {
    $item = Get-Item -LiteralPath $Path
    $lastWriteUtc = $item.LastWriteTimeUtc.ToString("o")
    $fresh = ((Get-Date).ToUniversalTime() - $item.LastWriteTimeUtc).TotalHours -le $MaxAgeHours
    $status = if ($fresh) { "pass" } else { "warn" }
    $message = if ($fresh) { "artifact_present_and_fresh" } else { "artifact_present_but_stale" }
    if ($Evaluate) {
      $details = & $Evaluate $Path
      if ($details -and $details.PSObject.Properties["status"]) {
        $status = [string]$details.status
      }
      if ($details -and $details.PSObject.Properties["message"]) {
        $message = [string]$details.message
      }
    }
  }

  return [pscustomobject]@{
    name = $Name
    path = $Path
    status = $status
    exists = $exists
    fresh = $fresh
    last_write_time_utc = $lastWriteUtc
    message = $message
    details = $details
  }
}

function Convert-ChecksToMarkdown {
  param($Checks, [string]$GeneratedAtUtc, [string]$WorkspaceRoot, [string]$OverallStatus)

  $lines = @(
    "# VO3LK3R Dev-Agent Verify Report",
    ""
  )
  $lines += "- generated_at_utc: $GeneratedAtUtc"
  $lines += "- workspace: $WorkspaceRoot"
  $lines += "- overall_status: $OverallStatus"
  $lines += ""
  $lines += "| check | status | fresh | message |"
  $lines += "|---|---|---|---|"

  foreach ($check in $Checks) {
    $lines += "| $($check.name) | $($check.status) | $($check.fresh) | $($check.message) |"
  }

  $actionable = @($Checks | Where-Object { $_.status -in @("warn", "fail") })
  if (@($actionable).Count -gt 0) {
    $lines += ""
    $lines += "## Handlungshinweise"
    $lines += ""
    foreach ($check in $actionable) {
      $hint = Get-ActionHint -CheckName $check.name -Status $check.status
      $lines += "- $($check.name): $hint"
    }
  }

  $lines += ""
  $lines += "## Naechster Wartungsschritt"
  $lines += ""
  $lines += ("- " + (Get-NextMaintenanceHint -OverallStatus $OverallStatus))

  $lines += ""
  return ($lines -join "`n")
}

function Get-ActionHint {
  param(
    [string]$CheckName,
    [string]$Status
  )

  switch ($CheckName) {
    "system_map" { return "System-Map neu erzeugen: .\\05_SCRIPTS\\vo3lkr_map.ps1" }
    "agent_registry" { return "Agent-Registry neu erzeugen: .\\run_agent_registry.ps1" }
    "state_engine" { return "State Engine neu synchronisieren: .\\run_state_engine.ps1" }
    "observability" { return "Observability neu synchronisieren: .\\run_observability.ps1" }
    "dev_agent_status" { return "Dev-Agent-Status neu schreiben: .\\run_dev_agent_status.ps1" }
    "control_center_manifest" { return "Manifest pruefen: .\\run_control_center_manifest.ps1" }
    "control_menu" { return "Kontrollmenue-Skript pruefen: .\\run_control_menu.ps1 -SmokeTest" }
    "bootstrap_runner" { return "Foundation neu aufbauen: .\\run_dev_agent_bootstrap.ps1" }
    default {
      if ($Status -eq "fail") {
        return "Artefakt fehlt oder ist ungueltig. Erneut erzeugen und Verify danach wiederholen."
      }
      return "Artefakt ist auffaellig. Relevanten Teillauf erneut ausfuehren und dann Verify wiederholen."
    }
  }
}

function Get-NextMaintenanceHint {
  param([string]$OverallStatus)

  if ($OverallStatus -eq "pass") {
    return "Als naechstes den Healthcheck-Warnpunkt pruefen oder den Rootlauf mit .\\run_dev_agent.ps1 in den Regelbetrieb uebernehmen."
  }
  if ($OverallStatus -eq "warn") {
    return "Die Warnpunkte aus dem Abschnitt Handlungshinweise abarbeiten und danach .\\run_dev_agent_verify.ps1 erneut starten."
  }
  return "Die Fail-Punkte zuerst beheben und danach den kompletten Rootlauf mit .\\run_dev_agent.ps1 wiederholen."
}

$Workspace = Resolve-WorkspaceRoot -RequestedRoot $Workspace
$dataRoot = Join-Path $Workspace "01_CORE\dev_agent\data"
$runId = "dev_agent_verify_" + (Get-Date).ToUniversalTime().ToString("yyyyMMdd_HHmmss")
$reportJsonPath = Join-Path $dataRoot "verify_report.json"
$reportMdPath = Join-Path $dataRoot "verify_report.md"
$latestPath = Join-Path $dataRoot "verify_latest.json"

$checks = @(
  (Test-Artifact -Name "system_map" -Path (Join-Path $Workspace "01_CORE\system_map\out\SYSTEM_MAP.json") -Evaluate {
      param($Path)
      $json = Read-JsonFile -Path $Path
      if ($json -and $json.scan -and $json.scan.count -gt 0) {
        return [pscustomobject]@{ status = "pass"; message = ("modules=" + $json.scan.count) }
      }
      return [pscustomobject]@{ status = "fail"; message = "system_map_invalid" }
    }),
  (Test-Artifact -Name "agent_registry" -Path (Join-Path $Workspace "01_CORE\agent_registry\data\registry_summary.json") -Evaluate {
      param($Path)
      $json = Read-JsonFile -Path $Path
      if ($json -and $json.status -eq "ok") {
        return [pscustomobject]@{ status = "pass"; message = ("agents=" + $json.counts.total) }
      }
      return [pscustomobject]@{ status = "warn"; message = "registry_not_ok" }
    }),
  (Test-Artifact -Name "state_engine" -Path (Join-Path $Workspace "01_CORE\state_engine\data\current_state.json") -Evaluate {
      param($Path)
      $json = Read-JsonFile -Path $Path
      if ($json -and $json.orchestrator -and $json.orchestrator.overall_status -eq "ok") {
        return [pscustomobject]@{ status = "pass"; message = "state_ok" }
      }
      return [pscustomobject]@{ status = "warn"; message = "state_not_ok" }
    }),
  (Test-Artifact -Name "observability" -Path (Join-Path $Workspace "01_CORE\observability\data\latest.json") -Evaluate {
      param($Path)
      $json = Read-JsonFile -Path $Path
      if ($json -and $json.last_run_id) {
        return [pscustomobject]@{ status = "pass"; message = ("last_run_id=" + $json.last_run_id) }
      }
      return [pscustomobject]@{ status = "warn"; message = "observability_missing_run_id" }
    }),
  (Test-Artifact -Name "dev_agent_status" -Path (Join-Path $Workspace "01_CORE\dev_agent\data\dev_agent_status.json") -Evaluate {
      param($Path)
      $json = Read-JsonFile -Path $Path
      if ($json -and $json.status -eq "ok") {
        return [pscustomobject]@{ status = "pass"; message = "dev_agent_status_ok" }
      }
      return [pscustomobject]@{ status = "warn"; message = "dev_agent_status_not_ok" }
    }),
  (Test-Artifact -Name "control_center_manifest" -Path (Join-Path $Workspace "01_CORE\control_center\control_center_manifest.json") -MaxAgeHours (24 * 365 * 10) -Evaluate {
      param($Path)
      $json = Read-JsonFile -Path $Path
      if ($json -and $json.component -and $json.primary_server -and $json.primary_server.port) {
        return [pscustomobject]@{ status = "pass"; message = ("control_center_port=" + $json.primary_server.port) }
      }
      return [pscustomobject]@{ status = "fail"; message = "control_center_manifest_invalid" }
    }),
  (Test-Artifact -Name "control_menu" -Path (Join-Path $Workspace "run_control_menu.ps1") -MaxAgeHours (24 * 365 * 10)),
  (Test-Artifact -Name "bootstrap_runner" -Path (Join-Path $Workspace "run_dev_agent_bootstrap.ps1") -MaxAgeHours (24 * 365 * 10))
)

$overallStatus = if (@($checks | Where-Object { $_.status -eq "fail" }).Count -gt 0) {
  "fail"
} elseif (@($checks | Where-Object { $_.status -eq "warn" }).Count -gt 0) {
  "warn"
} else {
  "pass"
}

$generatedAtUtc = (Get-Date).ToUniversalTime().ToString("o")
$payload = [pscustomobject]@{
  schema_version = "1.0.0"
  run_id = $runId
  generated_at_utc = $generatedAtUtc
  workspace = $Workspace
  overall_status = $overallStatus
  counts = [pscustomobject]@{
    pass = @($checks | Where-Object { $_.status -eq "pass" }).Count
    warn = @($checks | Where-Object { $_.status -eq "warn" }).Count
    fail = @($checks | Where-Object { $_.status -eq "fail" }).Count
  }
  checks = $checks
}

Write-JsonFile -Path $reportJsonPath -Payload $payload -Depth 20
Set-Content -LiteralPath $reportMdPath -Encoding UTF8 -Value (Convert-ChecksToMarkdown -Checks $checks -GeneratedAtUtc $generatedAtUtc -WorkspaceRoot $Workspace -OverallStatus $overallStatus)
Write-JsonFile -Path $latestPath -Payload ([pscustomobject]@{
  updated_at_utc = $generatedAtUtc
  run_id = $runId
  overall_status = $overallStatus
  report_json = $reportJsonPath
  report_md = $reportMdPath
}) -Depth 10

Invoke-StatusRefresh -WorkspaceRoot $Workspace
$refreshedStatus = Read-JsonFile -Path (Join-Path $Workspace "01_CORE\dev_agent\data\dev_agent_status.json")
$statusCheck = @($checks | Where-Object { $_.name -eq "dev_agent_status" } | Select-Object -First 1)[0]
if ($statusCheck -and $refreshedStatus) {
  $statusCheck.exists = $true
  $statusCheck.fresh = $true
  $statusCheck.last_write_time_utc = (Get-Item -LiteralPath (Join-Path $Workspace "01_CORE\dev_agent\data\dev_agent_status.json")).LastWriteTimeUtc.ToString("o")
  $statusCheck.status = if ($refreshedStatus.status -eq "ok") { "pass" } else { "warn" }
  $statusCheck.message = if ($refreshedStatus.status -eq "ok") { "dev_agent_status_ok" } else { "dev_agent_status_not_ok" }
  $statusCheck.details = [pscustomobject]@{
    status = $statusCheck.status
    message = $statusCheck.message
  }
}

$overallStatus = if (@($checks | Where-Object { $_.status -eq "fail" }).Count -gt 0) {
  "fail"
} elseif (@($checks | Where-Object { $_.status -eq "warn" }).Count -gt 0) {
  "warn"
} else {
  "pass"
}
$payload.overall_status = $overallStatus
$payload.counts = [pscustomobject]@{
  pass = @($checks | Where-Object { $_.status -eq "pass" }).Count
  warn = @($checks | Where-Object { $_.status -eq "warn" }).Count
  fail = @($checks | Where-Object { $_.status -eq "fail" }).Count
}
Write-JsonFile -Path $reportJsonPath -Payload $payload -Depth 20
Set-Content -LiteralPath $reportMdPath -Encoding UTF8 -Value (Convert-ChecksToMarkdown -Checks $checks -GeneratedAtUtc $generatedAtUtc -WorkspaceRoot $Workspace -OverallStatus $overallStatus)
Write-JsonFile -Path $latestPath -Payload ([pscustomobject]@{
  updated_at_utc = $generatedAtUtc
  run_id = $runId
  overall_status = $overallStatus
  report_json = $reportJsonPath
  report_md = $reportMdPath
}) -Depth 10

$payload | ConvertTo-Json -Depth 20
if ($overallStatus -eq "fail") { exit 2 }
if ($overallStatus -eq "warn") { exit 1 }
exit 0
