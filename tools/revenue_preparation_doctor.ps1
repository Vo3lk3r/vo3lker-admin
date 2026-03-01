param(
    [string]$DocsDir = "vo3lkr_zero_friction_autopilot_pack_v1_3/docs/revenue_engine"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$base = Join-Path $root $DocsDir

$requiredFiles = @(
    "TOPIC_BACKLOG_DE.md",
    "DIGISTORE24_DUE_DILIGENCE_DE.md",
    "GO_NO_GO_UPLOAD_DE.md",
    "WEEK_EXECUTION_BOARD_DE.md",
    "RISK_REGISTER_DE.md",
    "TODAY_EXECUTION_CARD_DE.md",
    "VIDEO_1_EXECUTION_PACK_DE.md"
)

$missing = @()
foreach ($f in $requiredFiles) {
    $p = Join-Path $base $f
    if (-not (Test-Path $p)) {
        $missing += $f
    }
}

$flags = @{
    REVENUE_OFF = Test-Path (Join-Path $root "REVENUE_OFF")
    REVENUE_APPROVED = Test-Path (Join-Path $root "REVENUE_APPROVED")
}

$status = if ($missing.Count -eq 0) { "GRUEN" } else { "GELB" }
$decision = "NO-GO"
if ($flags.REVENUE_APPROVED -and -not $flags.REVENUE_OFF) {
    $decision = "GO-VORBEREITET (kein Publish)"
}

Write-Host "Revenue Preparation Doctor"
Write-Host "Status: $status"
Write-Host "Entscheidung: $decision"
Write-Host "REVENUE_OFF: $($flags.REVENUE_OFF)"
Write-Host "REVENUE_APPROVED: $($flags.REVENUE_APPROVED)"

if ($missing.Count -gt 0) {
    Write-Host "Fehlende Dateien:"
    foreach ($m in $missing) {
        Write-Host "- $m"
    }
} else {
    Write-Host "Alle Pflichtdateien vorhanden."
}

Write-Host "Naechste Schritte:"
Write-Host "1) Due Diligence und Review finalisieren."
Write-Host "2) GO/NO-GO in den Dokumenten aktualisieren."
Write-Host "3) Keine Veroeffentlichung ohne explizite Freigabe."
