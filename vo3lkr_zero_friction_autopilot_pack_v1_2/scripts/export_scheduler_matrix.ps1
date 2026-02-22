param(
    [string]$OutFile = "logs\scheduler_matrix_latest.md",
    [switch]$Quiet
)

$ErrorActionPreference = "Stop"

$packRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $packRoot
. (Join-Path $PSScriptRoot "scheduler_guard.ps1")

if (-not (Test-Path "logs")) {
    New-Item -ItemType Directory -Force -Path "logs" | Out-Null
}

$tasks = @(
    "VO3LK3R ZeroFriction Status v1.2",
    "VO3LK3R ZeroFriction Snapshot v1.2",
    "VO3LK3R ZeroFriction Health Summary v1.2",
    "VO3LK3R ZeroFriction OPS Snapshot v1.2",
    "VO3LK3R ZeroFriction Alert Guard v1.2",
    "VO3LK3R ZeroFriction Status Badge v1.2",
    "VO3LK3R ZeroFriction Release State v1.2",
    "VO3LK3R ZeroFriction Doctor v1.2",
    "VO3LK3R ZeroFriction Verify-All v1.2",
    "VO3LK3R ZeroFriction Status Board v1.2",
    "VO3LK3R ZeroFriction OPS Status Line v1.2"
)

function Get-TaskLine {
    param([string]$TaskName)
    $raw = & schtasks.exe /Query /TN $TaskName /V /FO LIST 2>$null
    if ($LASTEXITCODE -ne 0 -or -not $raw) {
        return "| $TaskName | nein | - | - | - | - |"
    }

    $map = @{}
    foreach ($line in $raw) {
        if ($line -match "^\s*([^:]+):\s*(.*)$") {
            $k = $matches[1].Trim()
            $v = $matches[2].Trim()
            $map[$k] = $v
        }
    }

    $status = $map["Status"]
    $lastResult = $map["Letztes Ergebnis"]
    $lastRun = $map["Letzte Laufzeit"]
    $nextRun = $map["Nächste Laufzeit"]

    return "| $TaskName | ja | $status | $lastResult | $lastRun | $nextRun |"
}

$scheduler = Test-SchedulerAccessible
$lines = @()
$lines += "# Scheduler Matrix (v1.2)"
$lines += ""
$lines += "Zeit: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
$lines += "Scheduler: " + ($(if ($scheduler.IsAccessible) { "OK" } else { "NICHT VERFUEGBAR" }))
if (-not $scheduler.IsAccessible) {
    $lines += "Grund: $($scheduler.Reason)"
}
$lines += ""
$lines += "| Task | Gefunden | Status | Letztes Ergebnis | Letzte Laufzeit | Nächste Laufzeit |"
$lines += "|---|---|---|---|---|---|"
if ($scheduler.IsAccessible) {
    foreach ($task in $tasks) {
        $lines += Get-TaskLine $task
    }
} else {
    foreach ($task in $tasks) {
        $lines += "| $task | nein | Scheduler nicht verfuegbar | - | - | - |"
    }
}

$lines -join [Environment]::NewLine | Set-Content -Encoding UTF8 -Path $OutFile
if (-not $Quiet) {
    Write-Host "Scheduler-Matrix geschrieben: $OutFile"
}
if ($scheduler.IsAccessible) {
    exit 0
}
exit 1
