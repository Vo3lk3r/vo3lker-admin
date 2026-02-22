param(
    [int]$RetentionDays = 14,
    [switch]$Apply
)

$ErrorActionPreference = "Stop"

$packRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $packRoot

$logsRoot = Join-Path $packRoot "logs"
if (-not (Test-Path $logsRoot)) {
    Write-Host "Keine logs/ gefunden. Nichts zu tun."
    exit 0
}

$cutoff = (Get-Date).AddDays(-1 * $RetentionDays)
$protected = @(
    "task_check_latest.json",
    "overall_status.txt",
    "status_latest.txt",
    "health_summary_latest.md",
    "ops_health_snapshot_latest.md",
    "alerts_latest.md",
    "status_badge_latest.txt",
    "status_board_latest.md",
    "scheduler_matrix_latest.md",
    "schedule_vs_runtime_latest.md",
    "doctor_latest.md",
    ".gitkeep"
)

$candidates = Get-ChildItem $logsRoot -File -Recurse |
    Where-Object {
        $_.LastWriteTime -lt $cutoff -and
        ($protected -notcontains $_.Name)
    }

if (-not $candidates) {
    Write-Host "Maintenance: keine alten Dateien gefunden (Retention $RetentionDays Tage)."
    exit 0
}

Write-Host "Maintenance: $($candidates.Count) Datei(en) älter als $RetentionDays Tage gefunden."

foreach ($file in $candidates) {
    $monthFolder = $file.LastWriteTime.ToString("yyyy-MM")
    $archiveDir = Join-Path $logsRoot (Join-Path "archive" $monthFolder)
    $target = Join-Path $archiveDir $file.Name

    if (-not $Apply) {
        Write-Host "[DRY-RUN] $($file.FullName) -> $target"
        continue
    }

    if (-not (Test-Path $archiveDir)) {
        New-Item -ItemType Directory -Force -Path $archiveDir | Out-Null
    }

    if (Test-Path $target) {
        $stamp = Get-Date -Format "yyyyMMdd_HHmmss"
        $target = Join-Path $archiveDir ("{0}__{1}{2}" -f $file.BaseName, $stamp, $file.Extension)
    }

    Move-Item -Path $file.FullName -Destination $target -Force
    Write-Host "[APPLY] $($file.FullName) -> $target"
}

if (-not $Apply) {
    Write-Host "Nur Vorschau. Für Ausführung: -Apply"
} else {
    Write-Host "Maintenance abgeschlossen."
}

exit 0
