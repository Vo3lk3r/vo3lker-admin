param(
    [string]$OutDir = "reports\revenue_engine",
    [string]$Risk = "MED",
    [string]$NextStep = "Topic priorisieren und Script-Review starten.",
    [string]$Pipeline = "Topic:IN_PROGRESS | Script:PENDING | Review:PENDING | Ready:NO",
    [string]$Funnel = "Beschreibung/CTA vorbereitet, Link noch Platzhalter",
    [string]$Digistore = "Kandidaten recherchiert, manuelle Prüfung offen"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

$date = Get-Date -Format "yyyy-MM-dd"
$time = Get-Date -Format "HH:mm:ss"
$targetDir = Join-Path $repoRoot $OutDir
New-Item -ItemType Directory -Path $targetDir -Force | Out-Null

$path = Join-Path $targetDir ($date + "__status_revenue_de.md")

$content = @"
# Revenue Engine Tagesstatus (DE) – $date
Zeit: $time

## Status
- Pipeline: $Pipeline
- Funnel: $Funnel
- Digistore24: $Digistore
- Risiko: **$Risk**
- Nächster Schritt: $NextStep

## SAFE MODE
- Keine Veröffentlichung ohne Bestätigung.
- Keine finanziellen Aktionen.
- Nur Vorbereitung und Transparenz.
"@

$content | Set-Content -Encoding UTF8 $path
Write-Host $path
Write-Host "Nächste Schritte:"
Write-Host "1) Statusdatei prüfen"
Write-Host "2) Bei Bedarf Parameter anpassen und erneut laufen lassen"
