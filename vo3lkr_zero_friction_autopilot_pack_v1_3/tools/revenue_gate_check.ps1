param(
    [string]$OutDir = "reports\revenue_engine"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

function Test-NonEmptyFile([string]$path) {
    if (-not (Test-Path $path)) { return $false }
    $item = Get-Item $path -ErrorAction SilentlyContinue
    if (-not $item) { return $false }
    return $item.Length -gt 0
}

$required = @(
    "docs\revenue_engine\TOPIC_BACKLOG_DE.md",
    "docs\revenue_engine\SCRIPT_V1_DE.md",
    "docs\revenue_engine\SCRIPT_V2_DE.md",
    "docs\revenue_engine\REVIEW_CHECKLIST_DE.md",
    "docs\revenue_engine\DIGISTORE24_DUE_DILIGENCE_DE.md",
    "docs\revenue_engine\VIDEO_DESCRIPTION_TEMPLATE_DE.md",
    "docs\revenue_engine\GO_NO_GO_UPLOAD_DE.md"
)

$missing = @()
foreach ($rel in $required) {
    if (-not (Test-NonEmptyFile (Join-Path $repoRoot $rel))) {
        $missing += $rel
    }
}

$v1 = Get-Content (Join-Path $repoRoot "docs\revenue_engine\SCRIPT_V1_DE.md") -Raw -Encoding UTF8
$v2 = Get-Content (Join-Path $repoRoot "docs\revenue_engine\SCRIPT_V2_DE.md") -Raw -Encoding UTF8
$tpl = Get-Content (Join-Path $repoRoot "docs\revenue_engine\VIDEO_DESCRIPTION_TEMPLATE_DE.md") -Raw -Encoding UTF8
$dd = Get-Content (Join-Path $repoRoot "docs\revenue_engine\DIGISTORE24_DUE_DILIGENCE_DE.md") -Raw -Encoding UTF8

$checks = [ordered]@{
    "Pflichtdateien vorhanden" = ($missing.Count -eq 0)
    "Affiliate-Hinweis in Script V1" = ($v1 -match "Affiliate-Link")
    "Affiliate-Hinweis in Script V2" = ($v2 -match "Affiliate-Link")
    "Disclaimer in Script V1" = ($v1 -match "Keine Einkommensgarantie")
    "Disclaimer in Script V2" = ($v2 -match "Keine Einkommensgarantie")
    "Platzhalter statt echtem Link" = ($tpl -match "\[AFFILIATE_LINK\]")
    "Due Diligence noch manuell offen" = ($dd -match "\[ \] Ja")
}

$allCore = $true
foreach ($k in $checks.Keys) {
    if ($k -eq "Due Diligence noch manuell offen") { continue }
    if (-not $checks[$k]) { $allCore = $false }
}

# SAFE MODE Gate: remains NO-GO while manual diligence is open.
$decision = "NO-GO"
$risk = "MED"
$reason = "SAFE MODE aktiv und/oder manuelle Due Diligence offen."
if ($allCore -and -not $checks["Due Diligence noch manuell offen"]) {
    $decision = "NO-GO"
    $risk = "LOW"
    $reason = "Technisch bereit, aber Veröffentlichung weiterhin gesperrt bis explizite Freigabe."
}

$date = Get-Date -Format "yyyy-MM-dd"
$targetDir = Join-Path $repoRoot $OutDir
New-Item -ItemType Directory -Force -Path $targetDir | Out-Null
$report = Join-Path $targetDir ($date + "__gate_check_de.md")

$lines = @()
$lines += "# Revenue Gate Check (DE) – $date"
$lines += "Zeit: $(Get-Date -Format HH:mm:ss)"
$lines += ""
$lines += "## Ergebnis"
$lines += "- Entscheidung: **$decision**"
$lines += "- Risiko: **$risk**"
$lines += "- Begründung: $reason"
$lines += ""
$lines += "## Prüfungen"
foreach ($k in $checks.Keys) {
    $mark = if ($checks[$k]) { "OK" } else { "FEHLT" }
    $lines += "- ${mark}: $k"
}
if ($missing.Count -gt 0) {
    $lines += ""
    $lines += "## Fehlende Dateien"
    foreach ($m in $missing) {
        $lines += "- $m"
    }
}
$lines += ""
$lines += "## Nächste Schritte"
$lines += "1. Due Diligence manuell fertigstellen."
$lines += "2. Review-Checklisten vollständig abhaken."
$lines += "3. Erneut Gate Check ausführen."

$lines | Set-Content -Encoding UTF8 $report
Write-Host $report
Write-Host "Nächste Schritte:"
Write-Host "1) Gate-Report lesen"
Write-Host "2) Offene Punkte schließen"
