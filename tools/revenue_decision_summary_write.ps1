param(
    [string]$Date = "",
    [string]$OutputDir = "vo3lkr_zero_friction_autopilot_pack_v1_3/docs/revenue_engine"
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

$file = Join-Path $dir ("TODAY_DECISION_SUMMARY_{0}_DE.md" -f $Date)

$content = @"
# Today Decision Summary (DE)
Datum: $Date
Modus: PREPARATION ONLY

## A/B Ergebnis
- Kandidat A (613423): [ ] GO [ ] NO-GO
- Kandidat B (333886): [ ] GO [ ] NO-GO
- Bevorzugter Kandidat: [ ]

## Gate-Status
- [ ] Due-Diligence vollstaendig
- [ ] Review-Checkliste vollstaendig
- [ ] Keine offenen HIGH-Risiken
- [ ] Freigabestatus dokumentiert

## Tagesentscheidung
- Gesamtstatus: [ ] NO-GO (Standard) [ ] GO-vorbereitet (ohne Publish)
- Naechster Schritt:
"@

Set-Content -Path $file -Value $content -Encoding UTF8
Write-Host "Decision-Summary erstellt: $file"
