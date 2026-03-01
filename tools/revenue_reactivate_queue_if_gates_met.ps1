param(
    [string]$DocsDir = "vo3lkr_zero_friction_autopilot_pack_v1_3/docs/revenue_engine",
    [switch]$Apply
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$docs = Join-Path $root $DocsDir
$queuePath = Join-Path $docs "REVIEW_QUEUE_CONTROLLED_PUBLISH_DE.md"
$riskPath = Join-Path $docs "RISK_REGISTER_DE.md"
$duePath = Join-Path $docs "DIGISTORE24_DUE_DILIGENCE_DE.md"
$reviewPath = Join-Path $docs "REVIEW_CHECKLIST_DE.md"

if (-not (Test-Path $queuePath)) { throw "Queue-Datei fehlt: $queuePath" }
if (-not (Test-Path $riskPath)) { throw "Risk-Datei fehlt: $riskPath" }
if (-not (Test-Path $duePath)) { throw "Due-Diligence-Datei fehlt: $duePath" }
if (-not (Test-Path $reviewPath)) { throw "Review-Datei fehlt: $reviewPath" }

$riskText = Get-Content $riskPath -Raw
$dueText = Get-Content $duePath -Raw
$reviewText = Get-Content $reviewPath -Raw

# Gate 1: no open HIGH risk (per risk section)
$highRiskOpen = $false
$riskSections = [regex]::Split($riskText, "(?m)^##\s+R\d+\s+-")
foreach ($sec in $riskSections) {
    if ($sec -match "Risiko:\s*HIGH" -and $sec -match "Status:\s*offen") {
        $highRiskOpen = $true
        break
    }
}
$gate1 = -not $highRiskOpen

# Gate 2:
# either GO path (candidate GO + final acceptance check)
# or conservative NO-GO documented path with explicit link disable
$gate2GoPath = ($dueText -match "Ergebnis A:\s*(.|\r|\n)*\[[xX]\]\s*GO" -or $dueText -match "Ergebnis B:\s*(.|\r|\n)*\[[xX]\]\s*GO") -and ($dueText -match "## Finale Gate-2-Abnahme(.|\r|\n)*\[[xX]\]")
$gate2NoGoPath = ($dueText -match "NO-GO fuer Kandidat A dokumentiert" -and $dueText -match "NO-GO fuer Kandidat B dokumentiert" -and $dueText -match "Linkeinsatz bis auf Weiteres deaktiviert" -and $dueText -match "Gate-2 als" -and $dueText -match "NO-GO dokumentiert")
$gate2 = $gate2GoPath -or $gate2NoGoPath

# Gate 3:
# either full Gate-3 acceptance (A/B/C/D checked)
# or alternative no-affiliate path documented (A/B/C checked + no-affiliate markers)
$gate3Full = ($reviewText -match "- \[x\] Alle Punkte in A abgeschlossen\.") -and `
             ($reviewText -match "- \[x\] Alle Punkte in B abgeschlossen\.") -and `
             ($reviewText -match "- \[x\] Alle Punkte in C abgeschlossen\.") -and `
             ($reviewText -match "- \[x\] Alle Punkte in D abgeschlossen\.")

$gate3NoAffiliate = ($reviewText -match "- \[x\] Alle Punkte in A abgeschlossen\.") -and `
                    ($reviewText -match "- \[x\] Alle Punkte in B abgeschlossen\.") -and `
                    ($reviewText -match "- \[x\] Alle Punkte in C abgeschlossen\.") -and `
                    ($reviewText -match "Due-Diligence als NO-GO dokumentiert") -and `
                    ($reviewText -match "ohne aktive Affiliate-Links")

$gate3 = $gate3Full -or $gate3NoAffiliate

Write-Host "Queue-Reaktivierung Gate-Check"
Write-Host "Gate1 (Risiko): $gate1"
Write-Host "Gate2 (Due Diligence): $gate2"
Write-Host "Gate3 (Review): $gate3"

if (-not ($gate1 -and $gate2 -and $gate3)) {
    Write-Host "Reaktivierung gestoppt: Mindestens ein Gate ist offen."
    Write-Host "Dry-Run beendet."
    exit 0
}

$queue = Get-Content $queuePath
$rows = $queue | Where-Object { $_ -match "^\|\s*RQ-\d+\s*\|" -and $_ -match "\|\s*BLOCKED\s*\|" }

if ($rows.Count -eq 0) {
    Write-Host "Keine BLOCKED-Items vorhanden."
    exit 0
}

Write-Host "BLOCKED-Items zur Reaktivierung: $($rows.Count)"
foreach ($row in $rows) {
    $parts = $row.Split("|")
    $id = $parts[1].Trim()
    $cmd = "pwsh -File .\tools\revenue_review_queue_update.ps1 -Id $id -Status READY_FOR_REVIEW -Risk MED -NextAction `"Final Review`" -Approval AUSSTEHEND"
    Write-Host $cmd
    if ($Apply) {
        Invoke-Expression $cmd
    }
}

if ($Apply) {
    Write-Host "Reaktivierung angewendet."
} else {
    Write-Host "Dry-Run: Keine Queue-Aenderung geschrieben."
}
