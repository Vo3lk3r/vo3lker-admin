param(
    [string]$DocsDir = "vo3lkr_zero_friction_autopilot_pack_v1_3/docs/revenue_engine"
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$docs = Join-Path $root $DocsDir
$queuePath = Join-Path $docs "REVIEW_QUEUE_CONTROLLED_PUBLISH_DE.md"
$riskPath = Join-Path $docs "RISK_REGISTER_DE.md"
$duePath = Join-Path $docs "DIGISTORE24_DUE_DILIGENCE_DE.md"
$checkPath = Join-Path $docs "REVIEW_CHECKLIST_DE.md"

if (-not (Test-Path $queuePath)) {
    throw "Queue-Datei fehlt: $queuePath"
}

$queue = Get-Content $queuePath
$rows = $queue | Where-Object { $_ -match "^\|\s*RQ-\d+\s*\|" }

$blocked = @()
foreach ($row in $rows) {
    $parts = $row.Split("|")
    if ($parts.Count -ge 7) {
        $id = $parts[1].Trim()
        $title = $parts[2].Trim()
        $status = $parts[3].Trim()
        $risk = $parts[4].Trim()
        if ($status -eq "BLOCKED") {
            $blocked += [PSCustomObject]@{
                Id = $id
                Titel = $title
                Risiko = $risk
            }
        }
    }
}

$approvedFlag = Test-Path (Join-Path $root "REVENUE_APPROVED")
$offFlag = Test-Path (Join-Path $root "REVENUE_OFF")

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

Write-Host "Controlled Publish - Unblock Plan"
Write-Host "REVENUE_APPROVED: $approvedFlag"
Write-Host "REVENUE_OFF: $offFlag"
Write-Host "HIGH-Risiko offen: $highRiskOpen"
Write-Host "BLOCKED-Items: $($blocked.Count)"

if ($blocked.Count -gt 0) {
    Write-Host "Blockierte Queue-Items:"
    foreach ($b in $blocked) {
        Write-Host "- $($b.Id): $($b.Titel) (Risiko $($b.Risiko))"
    }
}

Write-Host ""
Write-Host "Empfohlene Entblock-Reihenfolge:"
Write-Host "1) Risiken in $riskPath auf Status 'geschlossen' bringen."
Write-Host "2) Due-Diligence in $duePath vollstaendig abschliessen."
Write-Host "3) Review-Checkliste in $checkPath vollstaendig abhaken."
Write-Host "4) Explizite Freigabe bewusst setzen (REVENUE_APPROVED)."
Write-Host "5) Einzelne RQ-Items erst auf READY_FOR_REVIEW, dann ggf. APPROVED_FOR_UPLOAD_PREP setzen."
Write-Host ""
Write-Host "Beispiel (nur nach Freigabe):"
Write-Host "pwsh -File .\tools\revenue_review_queue_update.ps1 -Id RQ-001 -Status READY_FOR_REVIEW -Risk MED -NextAction `"Final Review`" -Approval AUSSTEHEND"
