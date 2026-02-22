param(
    [string]$OutFile = "logs\schedule_vs_runtime_latest.md",
    [switch]$Quiet
)

$ErrorActionPreference = "Stop"

$packRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $packRoot
. (Join-Path $PSScriptRoot "scheduler_guard.ps1")

if (-not (Test-Path "logs")) {
    New-Item -ItemType Directory -Force -Path "logs" | Out-Null
}

$expected = @(
    [pscustomobject]@{ Task = "VO3LK3R ZeroFriction Status v1.2"; Plan = "alle 30 Minuten" },
    [pscustomobject]@{ Task = "VO3LK3R ZeroFriction Snapshot v1.2"; Plan = "08:10 täglich" },
    [pscustomobject]@{ Task = "VO3LK3R ZeroFriction Health Summary v1.2"; Plan = "08:20 täglich" },
    [pscustomobject]@{ Task = "VO3LK3R ZeroFriction OPS Snapshot v1.2"; Plan = "08:30 täglich" },
    [pscustomobject]@{ Task = "VO3LK3R ZeroFriction Alert Guard v1.2"; Plan = "08:40 täglich" },
    [pscustomobject]@{ Task = "VO3LK3R ZeroFriction Status Badge v1.2"; Plan = "08:50 täglich" },
    [pscustomobject]@{ Task = "VO3LK3R ZeroFriction Release State v1.2"; Plan = "21:30 täglich" },
    [pscustomobject]@{ Task = "VO3LK3R ZeroFriction Doctor v1.2"; Plan = "21:40 täglich" },
    [pscustomobject]@{ Task = "VO3LK3R ZeroFriction Verify-All v1.2"; Plan = "21:50 täglich" },
    [pscustomobject]@{ Task = "VO3LK3R ZeroFriction Status Board v1.2"; Plan = "22:00 täglich" },
    [pscustomobject]@{ Task = "VO3LK3R ZeroFriction OPS Status Line v1.2"; Plan = "alle 30 Minuten" }
)

function Get-TaskInfo {
    param([string]$TaskName)
    $raw = & schtasks.exe /Query /TN $TaskName /V /FO LIST 2>$null
    if ($LASTEXITCODE -ne 0 -or -not $raw) {
        return [pscustomobject]@{
            Found = $false
            NextRun = "-"
            LastResult = "-"
        }
    }
    $map = @{}
    foreach ($line in $raw) {
        if ($line -match "^\s*([^:]+):\s*(.*)$") {
            $map[$matches[1].Trim()] = $matches[2].Trim()
        }
    }
    [pscustomobject]@{
        Found = $true
        NextRun = $map["Nächste Laufzeit"]
        LastResult = $map["Letztes Ergebnis"]
    }
}

$scheduler = Test-SchedulerAccessible
$lines = @()
$lines += "# Schedule vs Runtime (v1.2)"
$lines += ""
$lines += "Zeit: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
$lines += "Scheduler: " + ($(if ($scheduler.IsAccessible) { "OK" } else { "NICHT VERFUEGBAR" }))
if (-not $scheduler.IsAccessible) {
    $lines += "Grund: $($scheduler.Reason)"
}
$lines += ""
$lines += "| Task | Geplanter Slot | Gefunden | Nächste Laufzeit | Letztes Ergebnis |"
$lines += "|---|---|---|---|---|"
if ($scheduler.IsAccessible) {
    foreach ($row in $expected) {
        $info = Get-TaskInfo $row.Task
        $found = if ($info.Found) { "ja" } else { "nein" }
        $lines += "| $($row.Task) | $($row.Plan) | $found | $($info.NextRun) | $($info.LastResult) |"
    }
} else {
    foreach ($row in $expected) {
        $lines += "| $($row.Task) | $($row.Plan) | nein | - | - |"
    }
}

$lines -join [Environment]::NewLine | Set-Content -Encoding UTF8 -Path $OutFile
if (-not $Quiet) {
    Write-Host "Schedule-vs-Runtime geschrieben: $OutFile"
}
if ($scheduler.IsAccessible) {
    exit 0
}
exit 1
