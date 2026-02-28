param(
    [string]$ReviewChecklist = "docs\revenue_engine\REVIEW_CHECKLIST_DE.md",
    [string]$DueDiligence = "docs\revenue_engine\DIGISTORE24_DUE_DILIGENCE_DE.md",
    [string]$GoNoGo = "docs\revenue_engine\GO_NO_GO_UPLOAD_DE.md",
    [string]$ApprovalFile = "REVENUE_APPROVED"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

function Get-CheckedRatio([string]$content) {
    $all = @([regex]::Matches($content, "(?m)^\s*-\s*\[(x|X| )\]")).Count
    $done = @([regex]::Matches($content, "(?mi)^\s*-\s*\[(x|X)\]")).Count
    return [ordered]@{ all = $all; done = $done }
}

function Get-DueDiligenceOk([string]$content) {
    $yesCount = @([regex]::Matches($content, "(?mi)\[(x|X)\]\s*Ja")).Count
    $noCount = @([regex]::Matches($content, "(?mi)\[(x|X)\]\s*Nein")).Count
    $goCount = @([regex]::Matches($content, "(?mi)\[(x|X)\]\s*GO")).Count
    $noGoCount = @([regex]::Matches($content, "(?mi)\[(x|X)\]\s*NO-GO")).Count

    if ($noCount -gt 0 -or $noGoCount -gt 0) {
        return $false
    }
    if ($yesCount -ge 5 -and $goCount -ge 1) {
        return $true
    }
    return $false
}

$reviewPath = Join-Path $repoRoot $ReviewChecklist
$duePath = Join-Path $repoRoot $DueDiligence
$goNoGoPath = Join-Path $repoRoot $GoNoGo
$approvalPath = Join-Path $repoRoot $ApprovalFile

if (-not (Test-Path $reviewPath)) { throw "Review-Checkliste fehlt: $reviewPath" }
if (-not (Test-Path $duePath)) { throw "Due-Diligence fehlt: $duePath" }

$reviewText = Get-Content -Raw -Encoding UTF8 $reviewPath
$dueText = Get-Content -Raw -Encoding UTF8 $duePath

$ratio = Get-CheckedRatio $reviewText
$reviewComplete = ($ratio.all -gt 0 -and $ratio.done -eq $ratio.all)
$dueOk = Get-DueDiligenceOk $dueText
$approval = Test-Path $approvalPath

$scriptV1 = if ($reviewComplete) { "x" } else { " " }
$scriptV2 = if ($reviewComplete) { "x" } else { " " }
$dueMark = if ($dueOk) { "x" } else { " " }
$affiliateMark = if ($reviewComplete) { "x" } else { " " }
$claimsMark = if ($reviewComplete) { "x" } else { " " }
$linkMark = if ($dueOk) { "x" } else { " " }
$finalMark = if ($approval) { "x" } else { " " }

$reasons = @()
if (-not $reviewComplete) { $reasons += "Review-Checkliste ist nicht vollständig abgehakt." }
if (-not $dueOk) { $reasons += "Due-Diligence ist nicht vollständig auf GO gesetzt." }
if (-not $approval) { $reasons += "Finale Freigabe-Datei REVENUE_APPROVED fehlt." }

$decision = "NO-GO"
if ($reviewComplete -and $dueOk -and $approval) {
    $decision = "GO (nur Upload-bereit, nicht veröffentlichen)"
}

$today = Get-Date -Format "yyyy-MM-dd"
$statusLine = if ($decision -like "GO*") {
    "Alle Pflichtpunkte erfüllt. Veröffentlichung bleibt weiterhin nur nach expliziter Bestätigung erlaubt."
} else {
    ($reasons -join " ")
}

$out = @()
$out += "# Go/No-Go Entscheidung – Upload-Bereitschaft (DE)"
$out += "Stand: $today"
$out += "Modus: SAFE MODE"
$out += ""
$out += "## Entscheidungsregel"
$out += "Standard ist **NO-GO**."
$out += "Ein Wechsel auf **GO (nur Upload-bereit, nicht veröffentlichen)** ist erst erlaubt, wenn alle Pflichtpunkte erfüllt sind."
$out += ""
$out += "## Pflichtpunkte (alle = Ja)"
$out += "- [$scriptV1] Script V1 Review vollständig"
$out += "- [$scriptV2] Script V2 Review vollständig"
$out += "- [$dueMark] Due Diligence für gewählten Digistore24-Kandidaten vollständig"
$out += "- [$affiliateMark] Transparenter Affiliate-Hinweis in Beschreibung enthalten"
$out += "- [$claimsMark] Keine Einkommensgarantien / aggressiven Claims"
$out += "- [$linkMark] Linkeinsatz manuell freigegeben"
$out += "- [$finalMark] Finale Freigabe durch dich erteilt"
$out += ""
$out += "## Aktueller Status"
$out += "- Entscheidung: **$decision**"
$out += "- Begründung: $statusLine"
$out += ""
$out += "## Nächste Schritte"
$out += "1. Review-Checklisten final abhaken."
$out += "2. Due Diligence ausfüllen und dokumentieren."
$out += "3. Finale Freigabe nur bewusst setzen (Datei REVENUE_APPROVED)."

$out | Set-Content -Encoding UTF8 $goNoGoPath

Write-Host $goNoGoPath
Write-Host "Entscheidung: $decision"
if ($reasons.Count -gt 0) {
    Write-Host "Offene Punkte:"
    foreach ($r in $reasons) { Write-Host "- $r" }
}
Write-Host "Nächste Schritte:"
Write-Host "1) GO/NO-GO Datei prüfen"
Write-Host "2) Offene Punkte schließen und erneut laufen lassen"
