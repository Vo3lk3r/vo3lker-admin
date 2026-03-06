param(
  [string]$Root = "C:\Users\volke\Vo3lk3r",
  [switch]$SmokeTest
)

$ErrorActionPreference = "Stop"

function Resolve-FullPath {
  param([Parameter(Mandatory = $true)][string]$Path)
  return [System.IO.Path]::GetFullPath($Path).TrimEnd('\\')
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
  }
  catch {
    return $false
  }
}

$rootFull = Resolve-FullPath -Path $Root
$allowedRoot = Resolve-FullPath -Path "C:\Users\volke\Vo3lk3r"
if ($rootFull -ne $allowedRoot) { throw "Root ausserhalb erlaubter Sandbox." }

$opsDir = Join-Path $rootFull "01_CORE\ops"
$logDir = Join-Path $rootFull "04_OUTPUT\logs"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null

$preflightScript = Join-Path $opsDir "vo3lkr_policy_preflight.ps1"
$gateScript = Join-Path $opsDir "vo3lkr_governance_gate.ps1"
$snapshotScript = Join-Path $opsDir "vo3lkr_snapshot_run.ps1"
$rotateScript = Join-Path $opsDir "vo3lkr_backup_rotate.ps1"
$backupDailyScript = Join-Path $opsDir "vo3lkr_backup_daily.ps1"
$restoreScript = Join-Path $opsDir "restore_test.ps1"
$doctorScript = Join-Path $opsDir "vo3lkr_doctor.ps1"
$buildDashboardScript = Join-Path $rootFull "01_CORE\control_center_v5\build_dashboard.ps1"

function Get-LatestLogFile {
  param([string]$Pattern = "*.json")
  $latest = Get-ChildItem -LiteralPath $logDir -Filter $Pattern -File -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 1
  if ($latest) { return $latest.FullName }
  return "(kein Log gefunden)"
}

function Run-PreflightOrThrow {
  Write-Host "[INFO] Starte Preflight..." -ForegroundColor Cyan
  & pwsh -NoProfile -ExecutionPolicy Bypass -File $preflightScript | Out-Host
  if ($LASTEXITCODE -ne 0) {
    throw "Preflight fehlgeschlagen (ExitCode $LASTEXITCODE)."
  }
}

function Invoke-GateOrThrow {
  param(
    [Parameter(Mandatory = $true)][string]$Action,
    [string]$TaskId = "",
    [string]$NetworkToken = "",
    [string]$ApprovalToken = "",
    [string[]]$AllowPaths = @()
  )

  if (-not $TaskId) { $TaskId = "task_" + (Get-Date -Format "yyyyMMdd_HHmmss") }

  $args = @(
    "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", $gateScript,
    "-Action", $Action,
    "-Root", $rootFull,
    "-TaskId", $TaskId,
    "-NetworkToken", $NetworkToken,
    "-ApprovalToken", $ApprovalToken
  )

  foreach ($p in $AllowPaths) {
    $args += @("-AllowPaths", $p)
  }

  $raw = & pwsh @args
  $raw | Out-Host
  if ($LASTEXITCODE -ne 0) {
    throw "Governance Gate blockiert Aktion '$Action'."
  }
}

function Run-Action {
  param([Parameter(Mandatory = $true)][scriptblock]$Script)
  & $Script
  if ($LASTEXITCODE -ne 0) {
    throw "Aktion fehlgeschlagen (ExitCode $LASTEXITCODE)."
  }
}

function Show-Menu {
  Write-Host "===============================================" -ForegroundColor Green
  Write-Host " VO3LK3R AI Control Center v5 (Terminal-Menue)" -ForegroundColor Green
  Write-Host "===============================================" -ForegroundColor Green
  Write-Host "1) Policy Preflight pruefen"
  Write-Host "2) Snapshot DRYRUN"
  Write-Host "3) Snapshot APPLY"
  Write-Host "4) Backup Rotation DRYRUN"
  Write-Host "5) Backup Rotation APPLY"
  Write-Host "6) Daily Backup APPLY"
  Write-Host "7) Restore Test DRYRUN"
  Write-Host "8) Restore Test APPLY"
  Write-Host "9) Doctor ausfuehren"
  Write-Host "10) Dashboard-Daten bauen"
  Write-Host "11) Netzwerk-Token-Gate testen"
  Write-Host "0) Beenden"
  Write-Host ""
}

if ($SmokeTest) {
  Show-Menu
  Write-Host "SmokeTest erfolgreich." -ForegroundColor Green
  exit 0
}

while ($true) {
  if (Test-InteractiveConsole) {
    Clear-Host
  }
  Show-Menu

  $choice = Read-Host "Bitte Auswahl eingeben"

  try {
    switch ($choice) {
      "1" {
        Run-Action { & pwsh -NoProfile -ExecutionPolicy Bypass -File $preflightScript | Out-Host }
        Write-Host ("Letztes Log: " + (Get-LatestLogFile "preflight_*.json")) -ForegroundColor Yellow
      }
      "2" {
        Invoke-GateOrThrow -Action "snapshot_dryrun" -AllowPaths (Join-Path $rootFull "05_BACKUP")
        Run-Action { & pwsh -NoProfile -ExecutionPolicy Bypass -File $snapshotScript -Mode DRYRUN -Root $rootFull | Out-Host }
        Write-Host ("Letztes Log: " + (Get-LatestLogFile "snapshot_*.json")) -ForegroundColor Yellow
      }
      "3" {
        Run-PreflightOrThrow
        Invoke-GateOrThrow -Action "snapshot_apply" -AllowPaths (Join-Path $rootFull "05_BACKUP")
        Run-Action { & pwsh -NoProfile -ExecutionPolicy Bypass -File $snapshotScript -Mode APPLY -Root $rootFull | Out-Host }
        Write-Host ("Letztes Log: " + (Get-LatestLogFile "snapshot_*.json")) -ForegroundColor Yellow
      }
      "4" {
        Invoke-GateOrThrow -Action "rotate_dryrun" -AllowPaths (Join-Path $rootFull "05_BACKUP")
        Run-Action { & pwsh -NoProfile -ExecutionPolicy Bypass -File $rotateScript -Mode DRYRUN -Root $rootFull | Out-Host }
        Write-Host ("Letztes Log: " + (Get-LatestLogFile "backup_rotate_*.json")) -ForegroundColor Yellow
      }
      "5" {
        Run-PreflightOrThrow
        $approval = Read-Host "Destruktiver Schritt. Token eingeben (APPROVE_DESTRUCTIVE_STEP)"
        Invoke-GateOrThrow -Action "rotate_apply" -ApprovalToken $approval -AllowPaths (Join-Path $rootFull "05_BACKUP")
        Run-Action { & pwsh -NoProfile -ExecutionPolicy Bypass -File $rotateScript -Mode APPLY -Root $rootFull | Out-Host }
        Write-Host ("Letztes Log: " + (Get-LatestLogFile "backup_rotate_*.json")) -ForegroundColor Yellow
      }
      "6" {
        Run-PreflightOrThrow
        $approval = Read-Host "Destruktiver Schritt. Token eingeben (APPROVE_DESTRUCTIVE_STEP)"
        Invoke-GateOrThrow -Action "backup_daily_apply" -ApprovalToken $approval -AllowPaths (Join-Path $rootFull "05_BACKUP")
        Run-Action { & pwsh -NoProfile -ExecutionPolicy Bypass -File $backupDailyScript -Root $rootFull -Keep 14 -ApprovalToken $approval | Out-Host }
        Write-Host ("Letztes Log: " + (Get-LatestLogFile "backup_daily_*.json")) -ForegroundColor Yellow
      }
      "7" {
        Invoke-GateOrThrow -Action "restore_test_dryrun" -AllowPaths (Join-Path $rootFull "04_OUTPUT")
        Run-Action { & pwsh -NoProfile -ExecutionPolicy Bypass -File $restoreScript -Root $rootFull -Mode DRYRUN | Out-Host }
        Write-Host ("Letztes Log: " + (Get-LatestLogFile "restore_test_*.json")) -ForegroundColor Yellow
      }
      "8" {
        Run-PreflightOrThrow
        Invoke-GateOrThrow -Action "restore_test_apply" -AllowPaths (Join-Path $rootFull "04_OUTPUT")
        Run-Action { & pwsh -NoProfile -ExecutionPolicy Bypass -File $restoreScript -Root $rootFull -Mode APPLY | Out-Host }
        Write-Host ("Letztes Log: " + (Get-LatestLogFile "restore_test_*.json")) -ForegroundColor Yellow
      }
      "9" {
        Invoke-GateOrThrow -Action "doctor" -AllowPaths (Join-Path $rootFull "01_CORE")
        Run-Action { & pwsh -NoProfile -ExecutionPolicy Bypass -File $doctorScript | Out-Host }
        Write-Host ("Letztes Log: " + (Get-LatestLogFile "*.json")) -ForegroundColor Yellow
      }
      "10" {
        Invoke-GateOrThrow -Action "build_dashboard" -AllowPaths (Join-Path $rootFull "01_CORE\control_center_v5")
        Run-Action { & pwsh -NoProfile -ExecutionPolicy Bypass -File $buildDashboardScript -Root $rootFull | Out-Host }
        Write-Host ("Letztes Log: " + (Get-LatestLogFile "dashboard_build_*.json")) -ForegroundColor Yellow
      }
      "11" {
        $taskId = Read-Host "Task-ID fuer Netzwerktoken (z.B. net_001)"
        $token = Read-Host ("Token eingeben (NETWORK_OK:" + $taskId + ")")
        Invoke-GateOrThrow -Action "network_example" -TaskId $taskId -NetworkToken $token
        Write-Host "Netzwerk-Gate-Test erfolgreich." -ForegroundColor Green
      }
      "0" {
        Write-Host "Beende Control Center Menue." -ForegroundColor Green
        exit 0
      }
      default {
        Write-Host "Ungueltige Auswahl." -ForegroundColor Red
      }
    }
  }
  catch {
    Write-Host ("[FEHLER] " + $_.Exception.Message) -ForegroundColor Red
  }

  Write-Host ""
  Read-Host "ENTER druecken, um fortzufahren"
}
