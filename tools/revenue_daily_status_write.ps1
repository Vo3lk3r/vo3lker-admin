param(
    [string]$Date = "",
    [string]$OutputDir = "vo3lkr_zero_friction_autopilot_pack_v1_3/docs/revenue_engine",
    [switch]$OpenFolder
)

$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($Date)) {
    $Date = Get-Date -Format "yyyy-MM-dd"
}

$root = Split-Path -Parent $PSScriptRoot
$dir = Join-Path $root $OutputDir
if (-not (Test-Path $dir)) {
    New-Item -ItemType Directory -Path $dir -Force | Out-Null
}

$file = Join-Path $dir ("DAILY_STATUS_{0}_DE.md" -f $Date)
$now = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

$content = @"
# Daily Status Revenue Engine (DE)
Datum: $Date
Erstellt: $now
Modus: PREPARATION ONLY

## Kurzstatus
- Systemstatus: stabil
- Veroeffentlichung: gesperrt
- Externe Aktionen: nicht ausgefuehrt
- Finanzielle Aktionen: nicht ausgefuehrt

## Heute erledigt
- [ ] Themen-/Skriptarbeit
- [ ] Due-Diligence-Aktualisierung
- [ ] Risiko-Review
- [ ] GO/NO-GO-Status geprueft

## Offene Punkte
- [ ] Due Diligence A/B vollstaendig
- [ ] Review-Checkliste vollstaendig
- [ ] Freigabestatus dokumentiert

## Risikostatus
- Aktuell: MED
- Hinweis: Ohne vollstaendige Gates bleibt Status NO-GO.

## Naechster Schritt
- [ ] Naechste konkrete Aufgabe eintragen
"@

Set-Content -Path $file -Value $content -Encoding UTF8
Write-Host "Daily-Status erstellt: $file"

if ($OpenFolder) {
    Start-Process explorer.exe $dir
}
