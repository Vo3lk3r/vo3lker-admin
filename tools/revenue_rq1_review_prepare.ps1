param(
    [string]$Date = "",
    [string]$DocsDir = "vo3lkr_zero_friction_autopilot_pack_v1_3/docs/revenue_engine"
)

$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($Date)) {
    $Date = Get-Date -Format "yyyy-MM-dd"
}

$root = Split-Path -Parent $PSScriptRoot
$docs = Join-Path $root $DocsDir
$out = Join-Path $docs ("RQ-001_REVIEW_PREP_{0}_DE.md" -f $Date)

$approvedFlag = Test-Path (Join-Path $root "REVENUE_APPROVED")
$riskReg = Join-Path $docs "RISK_REGISTER_DE.md"
$due = Join-Path $docs "DIGISTORE24_DUE_DILIGENCE_DE.md"
$check = Join-Path $docs "REVIEW_CHECKLIST_DE.md"

$riskHighOpen = $false
if (Test-Path $riskReg) {
    $riskContent = Get-Content $riskReg -Raw
    if ($riskContent -match "Risiko:\s*HIGH" -and $riskContent -match "Status:\s*offen") {
        $riskHighOpen = $true
    }
}

$recommendation = "BLOCKED"
if ($approvedFlag -and -not $riskHighOpen) {
    $recommendation = "APPROVED_FOR_UPLOAD_PREP"
}

$text = @"
# RQ-001 Review Vorbereitung (DE)
Datum: $Date
Queue-ID: RQ-001
Inhalt: Video 1 - KI-Workflow fuer Einsteiger

## Vorpruefung
- REVENUE_APPROVED vorhanden: $approvedFlag
- Offene HIGH-Risiken erkannt: $riskHighOpen
- Due-Diligence-Datei: $due
- Review-Checkliste: $check

## Empfehlung
- Empfohlener Queue-Status: $recommendation

## Manuelle Entscheidung
- [ ] APPROVED_FOR_UPLOAD_PREP (nur mit expliziter Freigabe)
- [ ] BLOCKED
- Begruendung:

## Nächste Schritte
1. Checkliste und Due-Diligence final abgleichen.
2. Queue aktualisieren:
   pwsh -File .\tools\revenue_review_queue_update.ps1 -Id RQ-001 -Status <STATUS> -Risk MED -NextAction "<AKTION>" -Approval <AUSSTEHEND|MANUELL_FREIGEGEBEN|ABGELEHNT>
3. Danach Guardian scan und run-once laufen lassen.
"@

Set-Content -Path $out -Value $text -Encoding UTF8
Write-Host "RQ-001 Review Prep erstellt: $out"
