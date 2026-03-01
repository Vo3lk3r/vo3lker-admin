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
$queuePath = Join-Path $docs "REVIEW_QUEUE_CONTROLLED_PUBLISH_DE.md"
$outPath = Join-Path $docs ("CONTROLLED_PUBLISH_STATUS_{0}_DE.md" -f $Date)

if (-not (Test-Path $queuePath)) {
    throw "Queue-Datei fehlt: $queuePath"
}

$queue = Get-Content $queuePath
$rows = $queue | Where-Object { $_ -match "^\|\s*RQ-\d+\s*\|" }
$rqReady = 0
$rqApproved = 0
$rqBlocked = 0
foreach ($row in $rows) {
    $parts = $row.Split("|")
    if ($parts.Count -ge 4) {
        $statusVal = $parts[3].Trim()
        switch ($statusVal) {
            "READY_FOR_REVIEW" { $rqReady++ }
            "APPROVED_FOR_UPLOAD_PREP" { $rqApproved++ }
            "BLOCKED" { $rqBlocked++ }
        }
    }
}

$revenueOff = Test-Path (Join-Path $root "REVENUE_OFF")
$revenueApproved = Test-Path (Join-Path $root "REVENUE_APPROVED")

$risk = "MED"
if ($rqBlocked -gt 0) { $risk = "HIGH" }

$content = @"
# Statusbericht Controlled Publish (DE)
Datum: $Date

## Modus
- Aktiv: CONTROLLED PUBLISH
- Auto-Veroeffentlichung: deaktiviert
- Human-in-the-Loop: aktiv

## Queue Kennzahlen
- READY_FOR_REVIEW: $rqReady
- APPROVED_FOR_UPLOAD_PREP: $rqApproved
- BLOCKED: $rqBlocked

## Flags
- REVENUE_OFF: $revenueOff
- REVENUE_APPROVED: $revenueApproved

## Risiko
- Gesamt: $risk
- Hinweis: Ohne explizite Freigabe kein Upload und keine Veroeffentlichung.

## Guardrails
- Guardian bleibt aktiv.
- Decision Ledger bleibt aktiv.
- Keine finanziellen Aktionen.
- Keine externen Aktionen ohne Bestätigung.

## Naechster Schritt
- RQ-001 manuell reviewen und Status aktualisieren.
"@

Set-Content -Path $outPath -Value $content -Encoding UTF8
Write-Host "Controlled-Publish-Status erstellt: $outPath"
