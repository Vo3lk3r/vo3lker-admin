param(
    [string]$OutFile = "logs\ops_health_snapshot_latest.md",
    [switch]$Quiet
)

$ErrorActionPreference = "Stop"

$packRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $packRoot

function Get-TaskInfoSafe {
    param([string]$TaskName)
    $previousNativePreference = $null
    if (Get-Variable -Name PSNativeCommandUseErrorActionPreference -ErrorAction SilentlyContinue) {
        $previousNativePreference = $PSNativeCommandUseErrorActionPreference
        $PSNativeCommandUseErrorActionPreference = $false
    }

    try {
        $out = & schtasks.exe /Query /TN $TaskName /V /FO LIST 2>&1
        if ($LASTEXITCODE -ne 0 -or -not $out) {
            return @("Task nicht gefunden oder nicht abfragbar: $TaskName")
        }
        return $out
    } catch {
        return @("Task nicht gefunden oder nicht abfragbar: $TaskName")
    } finally {
        if ($null -ne $previousNativePreference) {
            $PSNativeCommandUseErrorActionPreference = $previousNativePreference
        }
    }
}

if (-not (Test-Path "logs")) {
    New-Item -ItemType Directory -Force -Path "logs" | Out-Null
}

$taskCheckScript = Join-Path $PSScriptRoot "check_all_tasks.ps1"
if (Test-Path $taskCheckScript) {
    try {
        & $taskCheckScript -AsJson -JsonOutFile "logs\task_check_latest.json" -StatusOutFile "logs\overall_status.txt" | Out-Null
    } catch {
        # non-fatal: snapshot report should still be written
    }
}

$statusLine = if (Test-Path "logs\status_latest.txt") {
    (Get-Content -Raw "logs\status_latest.txt").Trim()
} else {
    "STATUS-Datei nicht vorhanden."
}

$latestSnapshotDir = Get-ChildItem "logs\snapshots" -Directory -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1

$snapshotInfo = if ($latestSnapshotDir) {
    "$($latestSnapshotDir.Name) ($($latestSnapshotDir.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss')))"
} else {
    "Kein Snapshot-Verzeichnis gefunden."
}

$taskStatus = Get-TaskInfoSafe "VO3LK3R ZeroFriction Status v1.2"
$taskSnapshot = Get-TaskInfoSafe "VO3LK3R ZeroFriction Snapshot v1.2"
$taskHealth = Get-TaskInfoSafe "VO3LK3R ZeroFriction Health Summary v1.2"
$taskOpsSnapshot = Get-TaskInfoSafe "VO3LK3R ZeroFriction OPS Snapshot v1.2"
$taskAlertGuard = Get-TaskInfoSafe "VO3LK3R ZeroFriction Alert Guard v1.2"
$taskStatusBadge = Get-TaskInfoSafe "VO3LK3R ZeroFriction Status Badge v1.2"

$content = @"
# OPS Health Snapshot (v1.2)

Zeitpunkt: $(Get-Date -Format "yyyy-MM-dd HH:mm:ss")

## Artefakte
- One-Line Status: $statusLine
- Letzter Snapshot: $snapshotInfo
- Health Report: logs/health_summary_latest.md

## Task: VO3LK3R ZeroFriction Status v1.2
$(($taskStatus -join [Environment]::NewLine))

## Task: VO3LK3R ZeroFriction Snapshot v1.2
$(($taskSnapshot -join [Environment]::NewLine))

## Task: VO3LK3R ZeroFriction Health Summary v1.2
$(($taskHealth -join [Environment]::NewLine))

## Task: VO3LK3R ZeroFriction OPS Snapshot v1.2
$(($taskOpsSnapshot -join [Environment]::NewLine))

## Task: VO3LK3R ZeroFriction Alert Guard v1.2
$(($taskAlertGuard -join [Environment]::NewLine))

## Task: VO3LK3R ZeroFriction Status Badge v1.2
$(($taskStatusBadge -join [Environment]::NewLine))
"@

$content | Set-Content -Encoding UTF8 -Path $OutFile
if (-not $Quiet) {
    Write-Host "OPS Health Snapshot geschrieben: $OutFile"
}
exit 0
