param(
    [switch]$AsJson,
    [string]$JsonOutFile = "",
    [string]$StatusOutFile = ""
)

$ErrorActionPreference = "Stop"

$tasks = @(
    [pscustomobject]@{ Name = "VO3LK3R ZeroFriction Status v1.2"; Critical = $true },
    [pscustomobject]@{ Name = "VO3LK3R ZeroFriction Snapshot v1.2"; Critical = $true },
    [pscustomobject]@{ Name = "VO3LK3R ZeroFriction Health Summary v1.2"; Critical = $true },
    [pscustomobject]@{ Name = "VO3LK3R ZeroFriction OPS Snapshot v1.2"; Critical = $true },
    [pscustomobject]@{ Name = "VO3LK3R ZeroFriction Alert Guard v1.2"; Critical = $false },
    [pscustomobject]@{ Name = "VO3LK3R ZeroFriction Status Badge v1.2"; Critical = $false },
    [pscustomobject]@{ Name = "VO3LK3R ZeroFriction Release State v1.2"; Critical = $false },
    [pscustomobject]@{ Name = "VO3LK3R ZeroFriction Doctor v1.2"; Critical = $false },
    [pscustomobject]@{ Name = "VO3LK3R ZeroFriction Verify-All v1.2"; Critical = $false },
    [pscustomobject]@{ Name = "VO3LK3R ZeroFriction Status Board v1.2"; Critical = $false },
    [pscustomobject]@{ Name = "VO3LK3R ZeroFriction OPS Status Line v1.2"; Critical = $false }
)

function Test-SchedulerHealth {
    $schtasksPath = $null
    try {
        $cmd = Get-Command schtasks.exe -ErrorAction Stop
        $schtasksPath = $cmd.Source
    } catch {
        $fallback = Join-Path $env:WINDIR "System32\schtasks.exe"
        if (Test-Path $fallback) {
            $schtasksPath = $fallback
        }
    }

    if (-not $schtasksPath) {
        return [pscustomobject]@{
            Healthy = $false
            Reason = "schtasks.exe nicht gefunden"
            FailureType = "binary_missing"
            SchtasksPath = ""
        }
    }

    $probe = & $schtasksPath /Query /FO LIST 2>&1
    $code = $LASTEXITCODE
    $text = ($probe | Out-String).Trim()
    if ($code -eq 0) {
        return [pscustomobject]@{
            Healthy = $true
            Reason = ""
            FailureType = "none"
            SchtasksPath = $schtasksPath
        }
    }

    $infraPatterns = @(
        "Zugriff verweigert",
        "Das System kann den angegebenen Pfad nicht finden",
        "RPC-Server",
        "Taskplaner",
        "Dienst"
    )
    $isInfra = $false
    foreach ($p in $infraPatterns) {
        if ($text -match [regex]::Escape($p)) {
            $isInfra = $true
            break
        }
    }
    if (-not $text) {
        $text = "Unbekannter Scheduler-Fehler"
    }

    return [pscustomobject]@{
        Healthy = (-not $isInfra)
        Reason = $text
        FailureType = $(if ($isInfra) { "infra" } else { "query_failed" })
        SchtasksPath = $schtasksPath
    }
}

function Get-TaskSummary {
    param(
        [pscustomobject]$TaskDef,
        [bool]$SchedulerAvailable,
        [string]$SchedulerReason
    )
    $taskName = $TaskDef.Name
    $isCritical = [bool]$TaskDef.Critical

    if (-not $SchedulerAvailable) {
        return [pscustomobject]@{
            TaskName = $taskName
            Critical = $isCritical
            Found = $false
            Status = "Scheduler nicht verfuegbar"
            LastRun = "-"
            LastResult = "-"
            NextRun = "-"
            Reason = $SchedulerReason
        }
    }

    $raw = & schtasks.exe /Query /TN $TaskName /V /FO LIST 2>&1
    if ($LASTEXITCODE -ne 0 -or -not $raw) {
        $txt = ($raw | Out-String).Trim()
        if (-not $txt) { $txt = "-" }
        return [pscustomobject]@{
            TaskName = $TaskName
            Critical = $isCritical
            Found = $false
            Status = "Nicht gefunden"
            LastRun = "-"
            LastResult = "-"
            NextRun = "-"
            Reason = $txt
        }
    }

    $map = @{}
    foreach ($line in $raw) {
        if ($line -match "^\s*([^:]+):\s*(.*)$") {
            $k = $matches[1].Trim()
            $v = $matches[2].Trim()
            $map[$k] = $v
        }
    }

    [pscustomobject]@{
        TaskName = $TaskName
        Critical = $isCritical
        Found = $true
        Status = $map["Status"]
        LastRun = $map["Letzte Laufzeit"]
        LastResult = $map["Letztes Ergebnis"]
        NextRun = $map["Nächste Laufzeit"]
        Reason = ""
    }
}

$scheduler = Test-SchedulerHealth
$results = $tasks | ForEach-Object { Get-TaskSummary -TaskDef $_ -SchedulerAvailable $scheduler.Healthy -SchedulerReason $scheduler.Reason }

function Get-OverallStatus {
    param([array]$Items)
    $scope = $Items | Where-Object { $_.Critical }
    $missing = ($scope | Where-Object { -not $_.Found }).Count
    $bad = ($scope | Where-Object { $_.Found -and $_.LastResult -ne "0" }).Count
    if ($missing -eq 0 -and $bad -eq 0) { return "GRUEN" }
    if ($missing -gt 0) { return "ROT" }
    return "GELB"
}

$overallStatus = Get-OverallStatus -Items $results
$payload = [pscustomobject]@{
    generated_at = (Get-Date -Format "yyyy-MM-dd HH:mm:ss")
    overall_scope = "critical_tasks_only"
    overall_status = $overallStatus
    scheduler_healthy = $scheduler.Healthy
    scheduler_reason = $scheduler.Reason
    scheduler_failure_type = $scheduler.FailureType
    schtasks_path = $scheduler.SchtasksPath
    tasks = $results
}

if ($JsonOutFile) {
    $outPath = $JsonOutFile
    if (-not [System.IO.Path]::IsPathRooted($outPath)) {
        $outPath = Join-Path (Get-Location) $outPath
    }
    $outDir = Split-Path -Parent $outPath
    if ($outDir -and -not (Test-Path $outDir)) {
        New-Item -ItemType Directory -Force -Path $outDir | Out-Null
    }
    $tmp = "$outPath.tmp.$PID"
    $payload | ConvertTo-Json -Depth 5 | Set-Content -Encoding UTF8 -Path $tmp
    Move-Item -Path $tmp -Destination $outPath -Force
}

if ($StatusOutFile) {
    $statusPath = $StatusOutFile
    if (-not [System.IO.Path]::IsPathRooted($statusPath)) {
        $statusPath = Join-Path (Get-Location) $statusPath
    }
    $statusDir = Split-Path -Parent $statusPath
    if ($statusDir -and -not (Test-Path $statusDir)) {
        New-Item -ItemType Directory -Force -Path $statusDir | Out-Null
    }
    $tmpStatus = "$statusPath.tmp.$PID"
    Set-Content -Encoding UTF8 -Path $tmpStatus -Value $overallStatus
    Move-Item -Path $tmpStatus -Destination $statusPath -Force
}

if ($AsJson) {
    $payload | ConvertTo-Json -Depth 5
    exit 0
}

Write-Host ""
Write-Host "ZeroFriction v1.2 - Task Check"
Write-Host "Zeit: $(Get-Date -Format "yyyy-MM-dd HH:mm:ss")"
Write-Host ""
$results | Format-Table TaskName,Critical,Found,Status,LastResult,LastRun,NextRun -AutoSize
if (-not $scheduler.Healthy) {
    Write-Host ""
    Write-Host "Hinweis: Scheduler lokal nicht verfuegbar. Grund:"
    Write-Host $scheduler.Reason
}

$allOk = $overallStatus -eq "GRUEN"
Write-Host ""
if ($allOk) {
    Write-Host "Gesamtstatus: GRUEN (alle kritischen Tasks vorhanden, Letztes Ergebnis = 0)"
    exit 0
}

Write-Host "Gesamtstatus: GELB/ROT (mindestens ein kritischer Task fehlt oder Letztes Ergebnis != 0)"
exit 1
