param(
    [string]$OutFile = "logs\health_summary_latest.md",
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

$taskStatus = Get-TaskInfoSafe "VO3LK3R ZeroFriction Status v1.2"
$taskSnapshot = Get-TaskInfoSafe "VO3LK3R ZeroFriction Snapshot v1.2"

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

$summary = @"
# ZeroFriction Health Summary

Zeit: $(Get-Date -Format "yyyy-MM-dd HH:mm:ss")

## One-Line Status
$statusLine

## Letzter Snapshot
$snapshotInfo

## Task: VO3LK3R ZeroFriction Status v1.2
$(($taskStatus -join [Environment]::NewLine))

## Task: VO3LK3R ZeroFriction Snapshot v1.2
$(($taskSnapshot -join [Environment]::NewLine))
"@

if (-not (Test-Path "logs")) {
    New-Item -ItemType Directory -Force -Path "logs" | Out-Null
}

$summary | Set-Content -Encoding UTF8 -Path $OutFile
if (-not $Quiet) {
    Write-Host "Health Summary geschrieben: $OutFile"
}
exit 0
