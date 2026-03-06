[CmdletBinding()]
param(
  [string]$Workspace = "",
  [string]$Shortcut = "",
  [switch]$Json,
  [switch]$SmokeTest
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

function Get-MenuEntries {
  return @(
    [pscustomobject]@{ Key = "1"; Group = "Foundation"; Label = "Workspace System-Map erzeugen"; Script = ".\05_SCRIPTS\vo3lkr_map.ps1"; Args = @(); StatusKey = "system_map" },
    [pscustomobject]@{ Key = "2"; Group = "Foundation"; Label = "Agent-Registry aktualisieren"; Script = ".\run_agent_registry.ps1"; Args = @(); StatusKey = "agent_registry" },
    [pscustomobject]@{ Key = "3"; Group = "Foundation"; Label = "Dev-Agent Bootstrap"; Script = ".\run_dev_agent_bootstrap.ps1"; Args = @(); StatusKey = "bootstrap_runner" },
    [pscustomobject]@{ Key = "4"; Group = "Foundation"; Label = "Dev-Agent Status aktualisieren"; Script = ".\run_dev_agent_status.ps1"; Args = @(); StatusKey = "dev_agent_status" },
    [pscustomobject]@{ Key = "5"; Group = "Foundation"; Label = "Dev-Agent Verify"; Script = ".\run_dev_agent_verify.ps1"; Args = @(); StatusKey = "verify" },
    [pscustomobject]@{ Key = "13"; Group = "Foundation"; Label = "Commit-Vorbereitung"; Script = ".\run_dev_agent_commit_prep.ps1"; Args = @(); StatusKey = "commit_prep" },
    [pscustomobject]@{ Key = "14"; Group = "Foundation"; Label = "Taeglicher Dev-Agent-Lauf"; Script = ".\run_dev_agent_daily.ps1"; Args = @(); StatusKey = "daily" },
    [pscustomobject]@{ Key = "15"; Group = "Foundation"; Label = "Commit-Plan erzeugen"; Script = ".\run_dev_agent_commit_plan.ps1"; Args = @(); StatusKey = "commit_plan" },
    [pscustomobject]@{ Key = "16"; Group = "Foundation"; Label = "Stage-Plan erzeugen"; Script = ".\run_dev_agent_stage_plan.ps1"; Args = @(); StatusKey = "stage_plan" },
    [pscustomobject]@{ Key = "17"; Group = "Foundation"; Label = "Stage-Plan anwenden"; Script = ".\run_dev_agent_stage_apply.ps1"; Args = @(); StatusKey = "stage_apply" },
    [pscustomobject]@{ Key = "18"; Group = "Foundation"; Label = "Release-Prep-Report"; Script = ".\run_dev_agent_release_prep.ps1"; Args = @(); StatusKey = "release_prep" },
    [pscustomobject]@{ Key = "19"; Group = "Foundation"; Label = "Control-Center-Manifest pruefen"; Script = ".\run_control_center_manifest.ps1"; Args = @(); StatusKey = "control_center_manifest" },
    [pscustomobject]@{ Key = "20"; Group = "Foundation"; Label = "Dev-Agent Recovery"; Script = ".\run_dev_agent_recover.ps1"; Args = @(); StatusKey = "recover" },
    [pscustomobject]@{ Key = "21"; Group = "Foundation"; Label = "Push-Plan erzeugen"; Script = ".\run_dev_agent_push_plan.ps1"; Args = @(); StatusKey = "push_plan" },
    [pscustomobject]@{ Key = "22"; Group = "Foundation"; Label = "Secret-Env in Session laden"; Script = ".\run_load_secret_env.ps1"; Args = @(); StatusKey = "secret_env_loader" },
    [pscustomobject]@{ Key = "23"; Group = "Control"; Label = "Key-Health pruefen"; Script = ".\run_key_health.ps1"; Args = @(); StatusKey = "key_health" },
    [pscustomobject]@{ Key = "24"; Group = "Control"; Label = "Control-Center Refresh"; Script = ".\run_control_center_refresh.ps1"; Args = @(); StatusKey = "control_center_refresh" },
    [pscustomobject]@{ Key = "25"; Group = "Control"; Label = "Control-Center UX-Refresh"; Script = ".\run_control_center_ux_refresh.ps1"; Args = @(); StatusKey = "control_center_ux_refresh" },
    [pscustomobject]@{ Key = "26"; Group = "Control"; Label = "Control-Center Diagnose"; Script = ".\run_control_center_diagnose.ps1"; Args = @(); StatusKey = "control_center_diagnose" },
    [pscustomobject]@{ Key = "27"; Group = "Control"; Label = "Control-Center Stabilize"; Script = ".\run_control_center_stabilize.ps1"; Args = @(); StatusKey = "control_center_stabilize" },
    [pscustomobject]@{ Key = "6"; Group = "Control"; Label = "System-Orchestrator starten"; Script = ".\run_system.ps1"; Args = @("-DryRun"); StatusKey = "state_engine" },
    [pscustomobject]@{ Key = "7"; Group = "Control"; Label = "Healthcheck hardened"; Script = ".\run_healthcheck_hardened.ps1"; Args = @(); StatusKey = "healthcheck" },
    [pscustomobject]@{ Key = "8"; Group = "Control"; Label = "State Engine sync"; Script = ".\run_state_engine.ps1"; Args = @(); StatusKey = "state_engine" },
    [pscustomobject]@{ Key = "9"; Group = "Control"; Label = "Observability sync"; Script = ".\run_observability.ps1"; Args = @(); StatusKey = "observability" },
    [pscustomobject]@{ Key = "10"; Group = "Control"; Label = "Command Bus Snapshot"; Script = ".\run_command_bus.ps1"; Args = @("-Command", "snapshot"); StatusKey = "command_bus" },
    [pscustomobject]@{ Key = "11"; Group = "Control"; Label = "Inventory aktualisieren"; Script = ".\run_inventory.ps1"; Args = @(); StatusKey = "inventory" },
    [pscustomobject]@{ Key = "12"; Group = "Control"; Label = "Deutsches Ops-Menue"; Script = ".\run_vo3lkr_menu.ps1"; Args = @("-SmokeTest"); StatusKey = "control_menu" }
  )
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

function Get-LatestTimestamps {
  $map = @{}
  $candidates = @{
    system_map = "01_CORE\system_map\out\SYSTEM_MAP.json"
    agent_registry = "01_CORE\agent_registry\data\registry_summary.json"
    state_engine = "01_CORE\state_engine\data\current_state.json"
    observability = "01_CORE\observability\data\latest.json"
    dev_agent_status = "01_CORE\dev_agent\data\dev_agent_status.json"
    verify = "01_CORE\dev_agent\data\verify_report.json"
    bootstrap_runner = "run_dev_agent_bootstrap.ps1"
    control_menu = "run_control_menu.ps1"
    commit_prep = "01_CORE\dev_agent\data\commit_prep.json"
    commit_plan = "01_CORE\dev_agent\data\commit_plan.json"
    stage_plan = "01_CORE\dev_agent\data\stage_plan.ps1"
    release_prep = "01_CORE\dev_agent\data\release_prep.json"
    control_center_manifest = "01_CORE\control_center\control_center_manifest.json"
    recover = "01_CORE\dev_agent\data\recovery_latest.json"
    push_plan = "01_CORE\dev_agent\data\push_plan.json"
    secret_env_loader = "run_load_secret_env.ps1"
    key_health = "tools\healthcheck\out"
    control_center_refresh = "run_control_center_refresh.ps1"
    control_center_ux_refresh = "run_control_center_ux_refresh.ps1"
    control_center_diagnose = "01_CORE\dev_agent\data\control_center_diagnose_latest.json"
    control_center_stabilize = "run_control_center_stabilize.ps1"
    daily = "04_OUTPUT\output\dev_agent"
    healthcheck = "run_healthcheck_hardened.ps1"
    command_bus = "01_CORE\command_bus\data\latest.json"
    inventory = "04_OUTPUT\output\inventory\latest.json"
  }

  foreach ($key in $candidates.Keys) {
    $path = Join-Path $script:WorkspaceRoot $candidates[$key]
    if (Test-Path -LiteralPath $path) {
      if ($key -eq "daily" -and (Get-Item -LiteralPath $path).PSIsContainer) {
        $latestDaily = Get-ChildItem -LiteralPath $path -Directory -Recurse | Sort-Object LastWriteTime -Descending | Select-Object -First 1
        if ($latestDaily) {
          $map[$key] = $latestDaily.LastWriteTime.ToString("yyyy-MM-dd HH:mm")
        }
      } elseif ($key -eq "key_health") {
        $latestKeyHealth = Get-LatestKeyHealthReportPath
        if ($latestKeyHealth) {
          $map[$key] = (Get-Item -LiteralPath $latestKeyHealth).LastWriteTime.ToString("yyyy-MM-dd HH:mm")
        }
      } else {
        $map[$key] = (Get-Item -LiteralPath $path).LastWriteTime.ToString("yyyy-MM-dd HH:mm")
      }
    }
  }

  $latestHealthcheckReport = Get-LatestHealthcheckReportPath
  if ($latestHealthcheckReport) {
    $latestHealthDir = Get-Item -LiteralPath (Split-Path -Parent $latestHealthcheckReport)
    $map["healthcheck"] = $latestHealthDir.LastWriteTime.ToString("yyyy-MM-dd HH:mm")
  }

  return $map
}

function Get-LatestHealthcheckReportPath {
  $roots = @(
    (Join-Path $script:WorkspaceRoot "04_OUTPUT\output\task_logs\healthcheck"),
    (Join-Path $script:WorkspaceRoot "output\task_logs\healthcheck")
  )
  $latestHealth = $null
  foreach ($healthcheckRoot in $roots) {
    if (-not (Test-Path -LiteralPath $healthcheckRoot -PathType Container)) {
      continue
    }
    $candidate = Get-ChildItem -LiteralPath $healthcheckRoot -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($candidate -and (($null -eq $latestHealth) -or $candidate.LastWriteTime -gt $latestHealth.LastWriteTime)) {
      $latestHealth = $candidate
    }
  }
  if (-not $latestHealth) {
    return $null
  }
  $reportPath = Join-Path $latestHealth.FullName "report.md"
  if (Test-Path -LiteralPath $reportPath -PathType Leaf) {
    return $reportPath
  }
  return $null
}

function Get-LatestKeyHealthReportPath {
  $keyHealthRoot = Join-Path $script:WorkspaceRoot "tools\healthcheck\out"
  if (-not (Test-Path -LiteralPath $keyHealthRoot -PathType Container)) {
    return $null
  }
  $latestKeyHealth = Get-ChildItem -LiteralPath $keyHealthRoot -Filter "key_health_*.json" -File | Sort-Object LastWriteTime -Descending | Select-Object -First 1
  if ($latestKeyHealth) {
    return $latestKeyHealth.FullName
  }
  return $null
}

function Get-LatestManifestReportPath {
  $path = Join-Path $script:WorkspaceRoot "01_CORE\dev_agent\data\control_center_manifest_latest.json"
  if (Test-Path -LiteralPath $path -PathType Leaf) {
    return $path
  }
  return $null
}

function Get-LatestProbeReportPath {
  $path = Join-Path $script:WorkspaceRoot "01_CORE\dev_agent\data\control_center_probe_latest.json"
  if (Test-Path -LiteralPath $path -PathType Leaf) {
    return $path
  }
  return $null
}

function Get-LatestDiagnoseReportPath {
  $path = Join-Path $script:WorkspaceRoot "01_CORE\dev_agent\data\control_center_diagnose_latest.json"
  if (Test-Path -LiteralPath $path -PathType Leaf) {
    return $path
  }
  return $null
}

function Get-MenuStatusMap {
  $statusMap = @{}
  $devStatus = Read-JsonFile -Path (Join-Path $script:WorkspaceRoot "01_CORE\dev_agent\data\dev_agent_status.json")
  $verifyLatest = Read-JsonFile -Path (Join-Path $script:WorkspaceRoot "01_CORE\dev_agent\data\verify_latest.json")
  $commandBusLatest = Read-JsonFile -Path (Join-Path $script:WorkspaceRoot "01_CORE\command_bus\data\latest.json")
  $inventoryLatest = Read-JsonFile -Path (Join-Path $script:WorkspaceRoot "04_OUTPUT\output\inventory\latest.json")
  $commitPrep = Read-JsonFile -Path (Join-Path $script:WorkspaceRoot "01_CORE\dev_agent\data\commit_prep.json")
  $commitPlan = Read-JsonFile -Path (Join-Path $script:WorkspaceRoot "01_CORE\dev_agent\data\commit_plan.json")
  $stagePlanPath = Join-Path $script:WorkspaceRoot "01_CORE\dev_agent\data\stage_plan.ps1"
  $releasePrep = Read-JsonFile -Path (Join-Path $script:WorkspaceRoot "01_CORE\dev_agent\data\release_prep.json")
  $controlCenterManifest = Read-JsonFile -Path (Join-Path $script:WorkspaceRoot "01_CORE\control_center\control_center_manifest.json")
  $recoverLatest = Read-JsonFile -Path (Join-Path $script:WorkspaceRoot "01_CORE\dev_agent\data\recovery_latest.json")
  $pushPlan = Read-JsonFile -Path (Join-Path $script:WorkspaceRoot "01_CORE\dev_agent\data\push_plan.json")
  $keyHealthRoot = Join-Path $script:WorkspaceRoot "tools\healthcheck\out"

  if ($devStatus -and $devStatus.artifacts) {
    foreach ($name in $devStatus.artifacts.PSObject.Properties.Name) {
      $artifact = $devStatus.artifacts.$name
      $statusMap[$name] = if ($artifact.check -and $artifact.check.exists -and $artifact.check.fresh) { "ok" } elseif ($artifact.check -and $artifact.check.exists) { "warn" } else { "fail" }
    }
  }

  if ($verifyLatest) {
    $statusMap["verify"] = [string]$verifyLatest.overall_status
  }
  if ($commitPrep) {
    $statusMap["commit_prep"] = "ok"
  }
  if ($commitPlan) {
    $statusMap["commit_plan"] = "ok"
  }
  if (Test-Path -LiteralPath $stagePlanPath -PathType Leaf) {
    $statusMap["stage_plan"] = "ok"
    $statusMap["stage_apply"] = "ok"
  }
  if ($releasePrep) {
    $statusMap["release_prep"] = "ok"
  }
  if ($controlCenterManifest) {
    $statusMap["control_center_manifest"] = if ($controlCenterManifest.component -and $controlCenterManifest.primary_server) { "ok" } else { "warn" }
  }
  if ($recoverLatest) {
    $statusMap["recover"] = [string]$recoverLatest.overall_status
  }
  if ($pushPlan) {
    $statusMap["push_plan"] = "ok"
  }
  if (Test-Path -LiteralPath (Join-Path $script:WorkspaceRoot "run_load_secret_env.ps1") -PathType Leaf) {
    $statusMap["secret_env_loader"] = "ok"
  }
  if (Test-Path -LiteralPath (Join-Path $script:WorkspaceRoot "run_control_center_refresh.ps1") -PathType Leaf) {
    $statusMap["control_center_refresh"] = "ok"
  }
  if (Test-Path -LiteralPath (Join-Path $script:WorkspaceRoot "run_control_center_ux_refresh.ps1") -PathType Leaf) {
    $statusMap["control_center_ux_refresh"] = "ok"
  }
  $diagnoseLatest = Read-JsonFile -Path (Join-Path $script:WorkspaceRoot "01_CORE\dev_agent\data\control_center_diagnose_latest.json")
  if ($diagnoseLatest) {
    $statusMap["control_center_diagnose"] = [string]$diagnoseLatest.overall_status
  } elseif (Test-Path -LiteralPath (Join-Path $script:WorkspaceRoot "run_control_center_diagnose.ps1") -PathType Leaf) {
    $statusMap["control_center_diagnose"] = "ok"
  }
  if (Test-Path -LiteralPath (Join-Path $script:WorkspaceRoot "run_control_center_stabilize.ps1") -PathType Leaf) {
    $statusMap["control_center_stabilize"] = "ok"
  }
  if (Test-Path -LiteralPath $keyHealthRoot -PathType Container) {
    $latestKeyHealth = Get-ChildItem -LiteralPath $keyHealthRoot -Filter "key_health_*.json" -File | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($latestKeyHealth) {
      $keyHealth = Read-JsonFile -Path $latestKeyHealth.FullName
      if ($keyHealth -and $keyHealth.ok -eq $true) {
        $statusMap["key_health"] = "ok"
      } elseif ($keyHealth) {
        $statusMap["key_health"] = "warn"
      }
    }
  }
  $dailyRoot = Join-Path $script:WorkspaceRoot "04_OUTPUT\output\dev_agent"
  if (Test-Path -LiteralPath $dailyRoot -PathType Container) {
    $latestDaily = Get-ChildItem -LiteralPath $dailyRoot -Directory -Recurse | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($latestDaily) {
      $statusMap["daily"] = "ok"
    }
  }

  $latestHealthReport = Get-LatestHealthcheckReportPath
  if ($latestHealthReport) {
    $latestHealth = Get-Item -LiteralPath (Split-Path -Parent $latestHealthReport)
    $ageHours = ((Get-Date) - $latestHealth.LastWriteTime).TotalHours
    $report = Read-JsonFile -Path (Join-Path $latestHealth.FullName "report.json")
    if ($report -and $report.summary -and $report.summary.fail -gt 0) {
      $statusMap["healthcheck"] = "fail"
    } elseif ($report -and $report.summary -and $report.summary.warn -gt 0) {
      $statusMap["healthcheck"] = "warn"
    } else {
      $statusMap["healthcheck"] = if ($ageHours -le 72) { "ok" } else { "warn" }
    }
  }

  if ($commandBusLatest) {
    $statusMap["command_bus"] = if ($commandBusLatest.counts.failed -gt 0 -or $commandBusLatest.counts.blocked -gt 0) { "warn" } else { "ok" }
  }

  if ($inventoryLatest) {
    $updatedAt = [datetime]::Parse($inventoryLatest.updated_at_utc)
    $statusMap["inventory"] = if (((Get-Date).ToUniversalTime() - $updatedAt).TotalHours -le 48) { "ok" } else { "warn" }
  }

  return $statusMap
}

function Get-StatusColor {
  param([string]$Status)
  switch ($Status) {
    "ok" { return "Green" }
    "pass" { return "Green" }
    "warn" { return "Yellow" }
    default { return "Red" }
  }
}

function Format-Status {
  param([string]$Status)
  if ([string]::IsNullOrWhiteSpace($Status)) {
    return "n/a"
  }
  return $Status
}

function Test-InteractiveConsole {
  try {
    if ($null -eq $Host -or $null -eq $Host.UI -or $null -eq $Host.UI.RawUI) {
      return $false
    }
    if ([Console]::IsInputRedirected -or [Console]::IsOutputRedirected -or [Console]::IsErrorRedirected) {
      return $false
    }
    $null = $Host.UI.RawUI.CursorPosition
    return $true
  } catch {
    return $false
  }
}

function Show-Menu {
  param([object[]]$Entries)

  $statusMap = Get-MenuStatusMap
  $timeMap = Get-LatestTimestamps

  Write-Host "===============================================" -ForegroundColor Cyan
  Write-Host " VO3LK3R Hauptskript-Kontrollmenue" -ForegroundColor Cyan
  Write-Host "===============================================" -ForegroundColor Cyan

  Write-Host "Kurzbefehle: [b]=Bootstrap  [v]=Verify  [s]=Status  [c]=Commit-Prep  [d]=Daily  [p]=Commit-Plan  [g]=Stage-Plan  [a]=Stage-Apply  [r]=Release-Prep  [m]=Manifest  [x]=Recovery  [u]=Push-Plan  [e]=Env-Load  [k]=Key-Health  [h]=Healthcheck  [f]=Refresh  [y]=UX-Refresh  [z]=Diagnose  [q]=Stabilize" -ForegroundColor DarkGray
  Write-Host ""

  foreach ($group in @($Entries.Group | Select-Object -Unique)) {
    Write-Host ("[{0}]" -f $group) -ForegroundColor DarkCyan
    foreach ($entry in @($Entries | Where-Object { $_.Group -eq $group })) {
      $status = Format-Status -Status $statusMap[$entry.StatusKey]
      $lastRun = if ($timeMap.ContainsKey($entry.StatusKey)) { $timeMap[$entry.StatusKey] } else { "-" }
      Write-Host ("{0}) {1}" -f $entry.Key, $entry.Label) -ForegroundColor White
      Write-Host ("    status={0}  last={1}" -f $status, $lastRun) -ForegroundColor (Get-StatusColor -Status $status)
    }
    Write-Host ""
  }

  $latestHealthcheckReport = Get-LatestHealthcheckReportPath
  if ($latestHealthcheckReport) {
    Write-Host ("Neuester Healthcheck-Report: {0}" -f $latestHealthcheckReport) -ForegroundColor DarkGray
    Write-Host ""
  }
  $latestKeyHealthReport = Get-LatestKeyHealthReportPath
  if ($latestKeyHealthReport) {
    Write-Host ("Neuester Key-Health-Report: {0}" -f $latestKeyHealthReport) -ForegroundColor DarkGray
    Write-Host ""
  }
  $latestManifestReport = Get-LatestManifestReportPath
  if ($latestManifestReport) {
    Write-Host ("Neuester Manifest-Report: {0}" -f $latestManifestReport) -ForegroundColor DarkGray
    Write-Host ""
  }
  $latestProbeReport = Get-LatestProbeReportPath
  if ($latestProbeReport) {
    Write-Host ("Neuester Probe-Report: {0}" -f $latestProbeReport) -ForegroundColor DarkGray
    Write-Host ""
  }
  $latestDiagnoseReport = Get-LatestDiagnoseReportPath
  if ($latestDiagnoseReport) {
    Write-Host ("Neuester Diagnose-Report: {0}" -f $latestDiagnoseReport) -ForegroundColor DarkGray
    Write-Host ""
  }
  Write-Host "0) Beenden"
  Write-Host ""
}

function Resolve-ShortcutKey {
  param([string]$Choice)

  switch ($Choice.Trim().ToLowerInvariant()) {
    "b" { return "3" }
    "v" { return "5" }
    "s" { return "4" }
    "c" { return "13" }
    "d" { return "14" }
    "h" { return "7" }
    "p" { return "15" }
    "g" { return "16" }
    "a" { return "17" }
    "r" { return "18" }
    "m" { return "19" }
    "x" { return "20" }
    "u" { return "21" }
    "e" { return "22" }
    "k" { return "23" }
    "f" { return "24" }
    "y" { return "25" }
    "z" { return "26" }
    "q" { return "27" }
    default { return $Choice }
  }
}

function Get-MenuResultSummary {
  param([pscustomobject]$Entry, [string[]]$Output)

  $lines = @($Output | Where-Object { $_ -ne $null } | ForEach-Object { $_.ToString() })
  $summary = [ordered]@{}

  switch ($Entry.StatusKey) {
    "secret_env_loader" {
      foreach ($line in $lines) {
        if ($line -match 'Loaded\s+(\d+)\/(\d+)\s+keys') {
          $summary["loaded_count"] = [int]$matches[1]
          $summary["requested_count"] = [int]$matches[2]
          break
        }
      }
    }
    "key_health" {
      foreach ($line in $lines) {
        if ($line -match 'OK=(True|False)\s+GH=([-\d]+)\s+OA=([-\d]+)\s+TG=([-\d]+)') {
          $summary["ok"] = ($matches[1] -eq "True")
          $summary["github_status"] = [int]$matches[2]
          $summary["openai_status"] = [int]$matches[3]
          $summary["telegram_status"] = [int]$matches[4]
        } elseif ($line -match '^Report:\s+(.+)$') {
          $summary["report_path"] = $matches[1].Trim()
        }
      }
    }
    "control_center_refresh" {
      foreach ($line in $lines) {
        if ($line -match '^overall_status=(.+)$') {
          $summary["overall_status"] = $matches[1].Trim()
        } elseif ($line -match '^\[(OK|WARN)\]\s+(.+)$') {
          if (-not $summary.Contains("steps")) {
            $summary["steps"] = @()
          }
          $summary["steps"] += [pscustomobject]@{
            status = $matches[1].ToLowerInvariant()
            label = $matches[2].Trim()
          }
        }
      }
    }
    "control_center_ux_refresh" {
      foreach ($line in $lines) {
        if ($line -match '^overall_status=(.+)$') {
          $summary["overall_status"] = $matches[1].Trim()
        } elseif ($line -match '^\[(OK|WARN)\]\s+(.+)$') {
          if (-not $summary.Contains("steps")) {
            $summary["steps"] = @()
          }
          $summary["steps"] += [pscustomobject]@{
            status = $matches[1].ToLowerInvariant()
            label = $matches[2].Trim()
          }
        }
      }
    }
    "control_center_diagnose" {
      foreach ($line in $lines) {
        if ($line -match '^overall_status=(.+)$') {
          $summary["overall_status"] = $matches[1].Trim()
        } elseif ($line -match '^listener_active=(.+)\s+listener_pid=([-\d]+)\s+pid_matches_listener=(.+)$') {
          $summary["listener_active"] = [System.Convert]::ToBoolean($matches[1])
          $summary["listener_pid"] = [int]$matches[2]
          $summary["pid_matches_listener"] = [System.Convert]::ToBoolean($matches[3])
        } elseif ($line -match '^Report:\s+(.+)$') {
          $summary["report_path"] = $matches[1].Trim()
        }
      }
    }
    "control_center_stabilize" {
      foreach ($line in $lines) {
        if ($line -match '^overall_status=(.+)$') {
          $summary["overall_status"] = $matches[1].Trim()
        } elseif ($line -match '^\[(OK|WARN)\]\s+(.+)$') {
          if (-not $summary.Contains("steps")) {
            $summary["steps"] = @()
          }
          $summary["steps"] += [pscustomobject]@{
            status = $matches[1].ToLowerInvariant()
            label = $matches[2].Trim()
          }
        }
      }
    }
  }

  return [pscustomobject]$summary
}

function Invoke-MenuEntry {
  param([pscustomobject]$Entry)

  $scriptPath = Join-Path $script:WorkspaceRoot ($Entry.Script.TrimStart(".\"))
  if (-not (Test-Path -LiteralPath $scriptPath -PathType Leaf)) {
    throw "Skript fehlt: $scriptPath"
  }

  $started = (Get-Date).ToUniversalTime().ToString("o")
  if (-not $Json) {
    Write-Host ("[RUN] {0}" -f $Entry.Label) -ForegroundColor Yellow
  }
  $output = & pwsh -NoProfile -ExecutionPolicy Bypass -File $scriptPath @($Entry.Args) 2>&1
  $exitCode = if ($null -ne $LASTEXITCODE) { [int]$LASTEXITCODE } else { 0 }
  if ($exitCode -ne 0) {
    throw "Skript fehlgeschlagen mit ExitCode ${exitCode}: $scriptPath"
  }
  return [pscustomobject]@{
    key = $Entry.Key
    label = $Entry.Label
    script = $scriptPath
    started_at_utc = $started
    exit_code = $exitCode
    summary = (Get-MenuResultSummary -Entry $Entry -Output @($output))
    output = @($output | ForEach-Object { $_.ToString() })
  }
}

$script:WorkspaceRoot = Resolve-WorkspaceRoot -RequestedRoot $Workspace
$entries = Get-MenuEntries

if ($Json) {
  if (-not [string]::IsNullOrWhiteSpace($Shortcut)) {
    $resolvedShortcut = Resolve-ShortcutKey -Choice $Shortcut
    $selectedShortcut = @($entries | Where-Object { $_.Key -eq $resolvedShortcut } | Select-Object -First 1)[0]
    if (-not $selectedShortcut) {
      throw "Unbekannter Shortcut: $Shortcut"
    }
    $result = Invoke-MenuEntry -Entry $selectedShortcut
    [pscustomobject]@{
      workspace = $script:WorkspaceRoot
      shortcut = $Shortcut
      resolved_key = $resolvedShortcut
      result = $result
      status = Get-MenuStatusMap
      timestamps = Get-LatestTimestamps
      latest_manifest_report = Get-LatestManifestReportPath
      latest_probe_report = Get-LatestProbeReportPath
      latest_diagnose_report = Get-LatestDiagnoseReportPath
    } | ConvertTo-Json -Depth 20
    exit 0
  }
  [pscustomobject]@{
    workspace = $script:WorkspaceRoot
    entries = @($entries | ForEach-Object {
      [pscustomobject]@{
        key = $_.Key
        group = $_.Group
        label = $_.Label
        status_key = $_.StatusKey
      }
    })
    status = Get-MenuStatusMap
    timestamps = Get-LatestTimestamps
    latest_healthcheck_report = Get-LatestHealthcheckReportPath
    latest_key_health_report = Get-LatestKeyHealthReportPath
    latest_manifest_report = Get-LatestManifestReportPath
    latest_probe_report = Get-LatestProbeReportPath
    latest_diagnose_report = Get-LatestDiagnoseReportPath
  } | ConvertTo-Json -Depth 20
  exit 0
}

if (-not [string]::IsNullOrWhiteSpace($Shortcut)) {
  $resolvedShortcut = Resolve-ShortcutKey -Choice $Shortcut
  $selectedShortcut = @($entries | Where-Object { $_.Key -eq $resolvedShortcut } | Select-Object -First 1)[0]
  if (-not $selectedShortcut) {
    throw "Unbekannter Shortcut: $Shortcut"
  }
  $null = Invoke-MenuEntry -Entry $selectedShortcut
  exit 0
}

if ($SmokeTest) {
  Show-Menu -Entries $entries
  Write-Host "SmokeTest erfolgreich." -ForegroundColor Green
  exit 0
}

while ($true) {
  if (Test-InteractiveConsole) {
    Clear-Host
  }

  Show-Menu -Entries $entries
  $choice = Resolve-ShortcutKey -Choice (Read-Host "Bitte Auswahl eingeben")

  if ($choice -eq "0") {
    Write-Host "Kontrollmenue beendet." -ForegroundColor Green
    exit 0
  }

  $selected = @($entries | Where-Object { $_.Key -eq $choice } | Select-Object -First 1)[0]
  if (-not $selected) {
    Write-Host "Ungueltige Auswahl." -ForegroundColor Red
    Start-Sleep -Seconds 1
    continue
  }

  try {
    Invoke-MenuEntry -Entry $selected
  } catch {
    Write-Host ("[FEHLER] " + $_.Exception.Message) -ForegroundColor Red
  }

  Write-Host ""
  Read-Host "ENTER druecken, um fortzufahren"
}
