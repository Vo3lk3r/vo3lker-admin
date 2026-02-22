param(
    [string]$OutFile = "logs\doctor_latest.md",
    [switch]$SkipRefreshTaskCheck,
    [switch]$Quiet
)

$ErrorActionPreference = "Stop"

$packRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $packRoot

if (-not (Test-Path "logs")) {
    New-Item -ItemType Directory -Force -Path "logs" | Out-Null
}

if (-not $SkipRefreshTaskCheck) {
    $checkScript = Join-Path $PSScriptRoot "check_all_tasks.ps1"
    if (Test-Path $checkScript) {
        & $checkScript -AsJson -JsonOutFile "logs\task_check_latest.json" -StatusOutFile "logs\overall_status.txt" | Out-Null
    }
}

function Read-IfExists {
    param([string]$Path, [string]$Fallback = "nicht vorhanden")
    if (Test-Path $Path) {
        return (Get-Content -Raw $Path).Trim()
    }
    return $Fallback
}

function File-Fact {
    param([string]$Path)
    if (-not (Test-Path $Path)) {
        return "- ${Path}: fehlt"
    }
    $item = Get-Item $Path
    return "- ${Path}: vorhanden ($($item.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss')), $($item.Length) Bytes)"
}

$overall = Read-IfExists "logs\overall_status.txt" "UNKNOWN"
$badge = Read-IfExists "logs\status_badge_latest.txt" "[STATUS] unknown"
$alertHead = if (Test-Path "logs\alerts_latest.md") {
    (Get-Content "logs\alerts_latest.md" -TotalCount 6) -join " "
} else {
    "alerts_latest.md fehlt"
}

$jsonInfo = if (Test-Path "logs\task_check_latest.json") {
    try {
        $json = Get-Content -Raw "logs\task_check_latest.json" | ConvertFrom-Json
        "generated_at=$($json.generated_at), overall_scope=$($json.overall_scope), overall_status=$($json.overall_status), scheduler_healthy=$($json.scheduler_healthy)"
    } catch {
        "task_check_latest.json ist unlesbar"
    }
} else {
    "task_check_latest.json fehlt"
}

$schedulerInfo = if (Test-Path "logs\task_check_latest.json") {
    try {
        $json = Get-Content -Raw "logs\task_check_latest.json" | ConvertFrom-Json
        if ($null -ne $json.scheduler_healthy -and -not $json.scheduler_healthy) {
            "Scheduler: NICHT VERFUEGBAR (`"$($json.scheduler_reason)`")"
        } else {
            "Scheduler: OK"
        }
    } catch {
        "Scheduler: Unbekannt (JSON unlesbar)"
    }
} else {
    "Scheduler: Unbekannt (kein task_check_latest.json)"
}

$lines = @()
$lines += "# Doctor Report (v1.2)"
$lines += ""
$lines += "Zeit: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
$lines += "Overall: $overall"
$lines += "Badge: $badge"
$lines += "TaskCheck: $jsonInfo"
$lines += $schedulerInfo
$lines += ""
$lines += "## Datei-Checks"
$lines += File-Fact "START_HERE_DE.md"
$lines += File-Fact "RELEASE_STATE_DE.md"
$lines += File-Fact "CHANGELOG_DE.md"
$lines += File-Fact "logs\task_check_latest.json"
$lines += File-Fact "logs\overall_status.txt"
$lines += File-Fact "logs\ops_health_snapshot_latest.md"
$lines += File-Fact "logs\alerts_latest.md"
$lines += File-Fact "logs\status_badge_latest.txt"
$lines += ""
$lines += "## Alert-Kopf"
$lines += $alertHead
$lines += ""
$lines += "## Urteil"
if ($overall -eq "GRUEN") {
    $lines += "- Systemzustand: OK"
    $lines += "- Empfehlung: Kein Eingriff erforderlich"
    $exitCode = 0
} else {
    $lines += "- Systemzustand: PRUEFEN"
    $schedulerDown = $false
    if (Test-Path "logs\task_check_latest.json") {
        try {
            $json2 = Get-Content -Raw "logs\task_check_latest.json" | ConvertFrom-Json
            if ($null -ne $json2.scheduler_healthy -and -not $json2.scheduler_healthy) {
                $schedulerDown = $true
            }
        } catch {
            $schedulerDown = $false
        }
    }
    if ($schedulerDown) {
        $lines += "- Empfehlung: zuerst scheduler_pruefen (`doctor_scheduler.ps1`), danach Task-Run erneut testen"
    } else {
        $lines += "- Empfehlung: check_all_tasks.ps1 und run_all_tasks_once.ps1 ausfuehren"
    }
    $exitCode = 1
}

$lines -join [Environment]::NewLine | Set-Content -Encoding UTF8 -Path $OutFile
if (-not $Quiet) {
    Write-Host "Doctor-Report geschrieben: $OutFile"
}
exit $exitCode
