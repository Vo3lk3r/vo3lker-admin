<#
README_DE:
Dieses Skript orchestriert die Vo3lk3r-Konsolidierung mit sicherem Snapshot-Verfahren.
Snapshots werden ausschließlich über das Modul `vo3lkr_snapshot.psm1` erstellt.
Governance wird vor Ausführung geprüft (Policy optional unter `system_core\router_v2\router_policy.yaml`).
Unabhängig von Parametern werden `01_SYSTEM\SECRETS` und `05_BACKUP` immer von Snapshot-Kopien ausgeschlossen.
Unerwartete Kopierfehler führen zu einem harten Abbruch.
#>

param(
  [string]$Root = "C:\Users\volke\Vo3lk3r",
  [ValidateSet("DRYRUN","APPLY")]
  [string]$Mode = "DRYRUN",
  [switch]$CreateDesktopShortcut
)

$ErrorActionPreference = "Stop"

function NowStamp {
  return (Get-Date).ToString("yyyyMMdd_HHmmss")
}

function NormalizePath([string]$path) {
  return [System.IO.Path]::GetFullPath($path).TrimEnd('\\')
}

$stamp = NowStamp
$OutDir = Join-Path $Root "04_OUTPUT"
$LogDir = Join-Path $OutDir "consolidation_logs"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

$LogTxt = Join-Path $LogDir ("consolidate_" + $stamp + ".txt")
$LogJson = Join-Path $LogDir ("consolidate_" + $stamp + ".json")

$actions = New-Object System.Collections.Generic.List[object]

function LogLine([string]$s) {
  $s | Tee-Object -FilePath $LogTxt -Append | Out-Null
}

function AddAction($type, $src, $dst, $note, $status) {
  $actions.Add([pscustomobject]@{
    ts = (Get-Date).ToString("s")
    type = $type
    src = $src
    dst = $dst
    note = $note
    status = $status
  }) | Out-Null
}

function EnsureDir([string]$p) {
  if (-not (Test-Path -LiteralPath $p)) {
    New-Item -ItemType Directory -Force -Path $p | Out-Null
    LogLine "MKDIR: $p"
    AddAction "MKDIR" $p "" "" "DONE"
  }
  else {
    LogLine "EXISTS: $p"
    AddAction "MKDIR" $p "" "" "SKIP_EXISTS"
  }
}

function SafeMove([string]$src, [string]$dst, [string]$note) {
  if (-not (Test-Path -LiteralPath $src)) {
    LogLine "SKIP (missing): $src"
    AddAction "MOVE" $src $dst $note "SKIP_MISSING"
    return
  }

  if (Test-Path -LiteralPath $dst) {
    LogLine "SKIP (dst exists): $dst   (src=$src)"
    AddAction "MOVE" $src $dst $note "SKIP_DST_EXISTS"
    return
  }

  if ($Mode -eq "DRYRUN") {
    LogLine "DRYRUN MOVE: $src  ->  $dst   [$note]"
    AddAction "MOVE" $src $dst $note "DRYRUN"
  }
  else {
    LogLine "MOVE: $src  ->  $dst   [$note]"
    Move-Item -LiteralPath $src -Destination $dst -Force -ErrorAction Stop
    AddAction "MOVE" $src $dst $note "DONE"
  }
}

function Get-GovernanceResult([string]$rootPath) {
  $policyPath = Join-Path $rootPath "system_core\router_v2\router_policy.yaml"
  $networkEnabled = $null

  if (Test-Path -LiteralPath $policyPath) {
    try {
      $lines = Get-Content -LiteralPath $policyPath -ErrorAction Stop
      foreach ($line in $lines) {
        $trimmed = $line.Trim()
        if ($trimmed.StartsWith("network_enabled:", [System.StringComparison]::OrdinalIgnoreCase)) {
          $value = $trimmed.Substring("network_enabled:".Length).Trim().ToLowerInvariant()
          if ($value -eq "true") {
            $networkEnabled = $true
          }
          elseif ($value -eq "false") {
            $networkEnabled = $false
          }
          else {
            return [pscustomobject]@{
              IsBlocked = $true
              ReasonCode = "POLICY_PARSE_ERROR"
              Message = "GOVERNANCE_BLOCKED reason=POLICY_PARSE_ERROR path=$policyPath"
              NetworkEnabled = $null
            }
          }
          break
        }
      }
    }
    catch {
      return [pscustomobject]@{
        IsBlocked = $true
        ReasonCode = "POLICY_READ_ERROR"
        Message = "GOVERNANCE_BLOCKED reason=POLICY_READ_ERROR path=$policyPath"
        NetworkEnabled = $null
      }
    }
  }

  if ($null -eq $networkEnabled) {
    return [pscustomobject]@{
      IsBlocked = $false
      ReasonCode = "POLICY_OPTIONAL_OR_MISSING"
      Message = "GOVERNANCE_OK reason=POLICY_OPTIONAL_OR_MISSING enforced_excludes=SECRETS,BACKUP"
      NetworkEnabled = $null
    }
  }

  if ($networkEnabled -eq $false) {
    return [pscustomobject]@{
      IsBlocked = $false
      ReasonCode = "POLICY_NETWORK_DISABLED"
      Message = "GOVERNANCE_OK reason=POLICY_NETWORK_DISABLED enforced_excludes=SECRETS,BACKUP"
      NetworkEnabled = $false
    }
  }

  return [pscustomobject]@{
    IsBlocked = $false
    ReasonCode = "POLICY_NETWORK_ENABLED"
    Message = "GOVERNANCE_OK reason=POLICY_NETWORK_ENABLED enforced_excludes=SECRETS,BACKUP"
    NetworkEnabled = $true
  }
}

function SafeCopySnapshot([string]$snapTarget) {
  $backupRoot = Join-Path $Root "05_BACKUP"
  EnsureDir $backupRoot
  EnsureDir $snapTarget

  LogLine "SNAPSHOT START -> $snapTarget"
  AddAction "SNAPSHOT_START" $Root $snapTarget "" "START"

  $modulePath = Join-Path $Root "01_CORE\ops\modules\vo3lkr_snapshot.psm1"
  if (-not (Test-Path -LiteralPath $modulePath)) {
    throw "Snapshot module not found: $modulePath"
  }

  Import-Module -Name $modulePath -Force -ErrorAction Stop

  $enforcedExcludes = @(
    (Join-Path $Root "01_SYSTEM\SECRETS"),
    (Join-Path $Root "05_BACKUP")
  )

  if ($Mode -eq "DRYRUN") {
    [void](Copy-Vo3lkrSnapshotSafe -Root $Root -SnapshotTarget $snapTarget -Mode "DRYRUN" -AdditionalExcludes $enforcedExcludes)
    LogLine "DRYRUN SNAPSHOT (exclude 01_SYSTEM\\SECRETS + 05_BACKUP)"
    AddAction "SNAPSHOT" $Root $snapTarget "exclude=01_SYSTEM\\SECRETS,05_BACKUP" "DRYRUN"
  }
  else {
    $snapshotStats = Copy-Vo3lkrSnapshotSafe -Root $Root -SnapshotTarget $snapTarget -Mode "APPLY" -AdditionalExcludes $enforcedExcludes
    LogLine ("SNAPSHOT APPLY: files_copied=" + $snapshotStats.FilesCopied + " dirs_created=" + $snapshotStats.DirectoriesCreated)
    AddAction "SNAPSHOT" $Root $snapTarget "exclude=01_SYSTEM\\SECRETS,05_BACKUP" "DONE"
  }

  LogLine "SNAPSHOT END"
  AddAction "SNAPSHOT_END" $Root $snapTarget "" "DONE"
}

function CreateShortcut([string]$targetFolder) {
  $desktop = [Environment]::GetFolderPath("Desktop")
  $lnk = Join-Path $desktop "Vo3lk3r.lnk"

  if ($Mode -eq "DRYRUN") {
    LogLine "DRYRUN SHORTCUT: would create $lnk -> $targetFolder"
    AddAction "SHORTCUT" $lnk $targetFolder "" "DRYRUN"
    return
  }

  $wsh = New-Object -ComObject WScript.Shell
  $sc = $wsh.CreateShortcut($lnk)
  $sc.TargetPath = $targetFolder
  $sc.WorkingDirectory = $targetFolder
  $sc.IconLocation = "$env:SystemRoot\System32\shell32.dll,3"
  $sc.Save()

  LogLine "SHORTCUT: created $lnk -> $targetFolder"
  AddAction "SHORTCUT" $lnk $targetFolder "" "DONE"
}

if (-not (Test-Path -LiteralPath $Root)) {
  throw "Root not found: $Root"
}

$governance = Get-GovernanceResult -rootPath (NormalizePath $Root)
Write-Output $governance.Message
LogLine $governance.Message
if ($governance.IsBlocked) {
  AddAction "GOVERNANCE" $Root "" $governance.ReasonCode "BLOCKED"
  throw $governance.Message
}
AddAction "GOVERNANCE" $Root "" $governance.ReasonCode "OK"

LogLine "== VO3LK3R CONSOLIDATE =="
LogLine "Root: $Root"
LogLine "Mode: $Mode"
LogLine "LogTxt: $LogTxt"
LogLine "LogJson: $LogJson"

EnsureDir (Join-Path $Root "01_CORE")
EnsureDir (Join-Path $Root "02_PROJECTS")
EnsureDir (Join-Path $Root "03_ARCHIVE")
EnsureDir (Join-Path $Root "04_OUTPUT")
EnsureDir (Join-Path $Root "05_BACKUP")
EnsureDir (Join-Path $Root "01_CORE\patchsets")
EnsureDir (Join-Path $Root "01_CORE\ops")
EnsureDir (Join-Path $Root "01_CORE\ops\modules")

$snap = Join-Path (Join-Path $Root "05_BACKUP") ("snapshot_" + $stamp)
SafeCopySnapshot $snap

SafeMove (Join-Path $Root "vo3lkr_runner_pack_BC_telemetry_trust_v1") (Join-Path $Root "01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1") "runner_pack_to_core"
SafeMove (Join-Path $Root "system_core") (Join-Path $Root ("03_ARCHIVE\system_core_" + $stamp)) "archive_old_system_core"
SafeMove (Join-Path $Root "VO3LK3R_META_CORE_PACK") (Join-Path $Root ("03_ARCHIVE\VO3LK3R_META_CORE_PACK_" + $stamp)) "archive_meta_core_pack"
SafeMove (Join-Path $Root "output") (Join-Path $Root ("04_OUTPUT\output_" + $stamp)) "move_output_under_04_OUTPUT"

if ($CreateDesktopShortcut) {
  CreateShortcut $Root
}

$actions | ConvertTo-Json -Depth 6 | Out-File -Encoding utf8 $LogJson
LogLine "DONE. Summary:"
LogLine ("Actions: " + $actions.Count)
LogLine ("Snapshot: " + $snap)

if ($Mode -eq "DRYRUN") {
  LogLine "NOTE: DRYRUN only. Nothing was moved/copied except folders/log files."
}
else {
  LogLine "NOTE: APPLY mode executed changes."
}
