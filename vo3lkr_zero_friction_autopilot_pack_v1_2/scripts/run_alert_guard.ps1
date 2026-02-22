param(
    [string]$StatusFile = "logs\overall_status.txt",
    [string]$OutFile = "logs\alerts_latest.md"
)

$ErrorActionPreference = "Stop"

$packRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $packRoot

if (-not (Test-Path "logs")) {
    New-Item -ItemType Directory -Force -Path "logs" | Out-Null
}

$status = if (Test-Path $StatusFile) {
    (Get-Content -Raw $StatusFile).Trim().ToUpperInvariant()
} else {
    "UNKNOWN"
}

$now = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

if ($status -eq "GRUEN") {
    $ok = @(
        "# Alert Guard",
        "",
        "Zeit: $now",
        "Status: GRUEN",
        "Aktion: Keine Warnung noetig."
    ) -join [Environment]::NewLine
    $ok | Set-Content -Encoding UTF8 -Path $OutFile
    Write-Host "Alert Guard: GRUEN, keine Warnung."
    exit 0
}

$body = @(
    "# ALERT (lokal)",
    "",
    "Zeit: $now",
    "Schweregrad: HOCH",
    "Statusquelle: $StatusFile",
    "Aktueller Status: $status",
    "",
    "## Aktion",
    "- Bitte scripts\\check_all_tasks.ps1 ausfuehren.",
    "- Danach Task-Logs und Scheduler-Ergebnisse pruefen.",
    "",
    "## Naechste Schritte",
    "1. powershell -ExecutionPolicy Bypass -File .\\scripts\\check_all_tasks.ps1",
    "2. powershell -ExecutionPolicy Bypass -File .\\scripts\\run_ops_health_snapshot.ps1"
) -join [Environment]::NewLine

$body | Set-Content -Encoding UTF8 -Path $OutFile
Write-Host "Alert Guard: WARNUNG geschrieben -> $OutFile"
exit 1
