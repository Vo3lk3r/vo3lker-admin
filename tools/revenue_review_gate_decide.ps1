param(
    [Parameter(Mandatory = $true)]
    [string]$Id,
    [string]$DocsDir = "vo3lkr_zero_friction_autopilot_pack_v1_3/docs/revenue_engine",
    [switch]$Apply
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$docs = Join-Path $root $DocsDir
$approvedFlag = Test-Path (Join-Path $root "REVENUE_APPROVED")
$offFlag = Test-Path (Join-Path $root "REVENUE_OFF")
$riskPath = Join-Path $docs "RISK_REGISTER_DE.md"
$queuePath = Join-Path $docs "REVIEW_QUEUE_CONTROLLED_PUBLISH_DE.md"

if (-not (Test-Path $queuePath)) {
    throw "Queue-Datei fehlt: $queuePath"
}

$highRiskOpen = $false
if (Test-Path $riskPath) {
    $riskText = Get-Content $riskPath -Raw
    $sections = [regex]::Split($riskText, "(?m)^##\s+R\d+\s+-")
    foreach ($sec in $sections) {
        if ($sec -match "Risiko:\s*HIGH" -and $sec -match "Status:\s*offen") {
            $highRiskOpen = $true
            break
        }
    }
}

$targetStatus = "BLOCKED"
$approval = "ABGELEHNT"
$nextAction = "High-Risk/Approval Gate schließen"
$risk = "HIGH"

if (-not $offFlag -and $approvedFlag -and -not $highRiskOpen) {
    $targetStatus = "APPROVED_FOR_UPLOAD_PREP"
    $approval = "MANUELL_FREIGEGEBEN"
    $nextAction = "Upload nur vorbereiten, nicht veröffentlichen"
    $risk = "MED"
}

Write-Host "Review Gate Entscheidung"
Write-Host "ID: $Id"
Write-Host "REVENUE_OFF: $offFlag"
Write-Host "REVENUE_APPROVED: $approvedFlag"
Write-Host "HIGH-Risiko offen: $highRiskOpen"
Write-Host "Empfehlung: $targetStatus ($approval)"

$updateCmd = "pwsh -File .\tools\revenue_review_queue_update.ps1 -Id $Id -Status $targetStatus -Risk $risk -NextAction `"$nextAction`" -Approval $approval"
Write-Host "Queue-Update-Befehl:"
Write-Host $updateCmd

if ($Apply) {
    Invoke-Expression $updateCmd
    Write-Host "Applied: Queue aktualisiert."
} else {
    Write-Host "Dry-Run: Keine Queue-Aenderung geschrieben."
}
