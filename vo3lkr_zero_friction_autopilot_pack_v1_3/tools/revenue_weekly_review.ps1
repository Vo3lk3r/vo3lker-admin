param(
    [string]$ReportDir = "reports\revenue_engine\history"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

$historyPath = Join-Path $repoRoot (Join-Path $ReportDir "revenue_history.jsonl")
$outPath = Join-Path $repoRoot (Join-Path $ReportDir "weekly_review_de.md")

New-Item -ItemType Directory -Force -Path (Split-Path -Parent $historyPath) | Out-Null

$entries = @()
if (Test-Path $historyPath) {
    foreach ($line in (Get-Content $historyPath -Encoding UTF8)) {
        if (-not $line) { continue }
        try { $entries += ($line | ConvertFrom-Json) } catch {}
    }
}

$recent = @($entries | Sort-Object date -Descending | Select-Object -First 7)
$total = $recent.Count
$go = @($recent | Where-Object { $_.decision -like "GO*" }).Count
$noGo = @($recent | Where-Object { $_.decision -eq "NO-GO" }).Count
$med = @($recent | Where-Object { $_.risk -eq "MED" }).Count
$high = @($recent | Where-Object { $_.risk -eq "HIGH" }).Count

$last = $null
if ($total -gt 0) { $last = $recent[0] }

$trend = "stabil"
if ($high -gt 0) { $trend = "kritisch" }
elseif ($noGo -ge 5) { $trend = "blockiert" }
elseif ($go -gt 0 -and $noGo -lt $go) { $trend = "verbessert" }

$prio = @()
if ($high -gt 0) {
    $prio += "Compliance-/Claim-Risiken sofort klären (HIGH vorhanden)."
}
if ($noGo -gt 0) {
    $prio += "No-Go Ursachen systematisch abarbeiten (Review + Due Diligence + Freigabe)."
}
if (-not (Test-Path (Join-Path $repoRoot "REVENUE_APPROVED"))) {
    $prio += "Freigabe bleibt bewusst offen (REVENUE_APPROVED fehlt)."
}
if ($prio.Count -eq 0) {
    $prio += "SAFE-MODE stabil halten und täglich weiter prüfen."
}

$lines = @()
$lines += "# Weekly Review – Revenue Engine (DE)"
$lines += "Zeit: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
$lines += ""
$lines += "## Kurzlage"
$lines += "- Zeitraum: letzte $total Einträge"
$lines += "- Trend: **$trend**"
$lines += "- GO: $go"
$lines += "- NO-GO: $noGo"
$lines += "- MED: $med"
$lines += "- HIGH: $high"
$lines += ""

if ($last) {
    $lines += "## Letzter Stand"
    $lines += "- Datum: $($last.date)"
    $lines += "- Entscheidung: $($last.decision)"
    $lines += "- Risiko: $($last.risk)"
    $lines += "- Nächster Schritt: $($last.next_step)"
    $lines += ""
}

$lines += "## Top-Prioritäten (nächste 7 Tage)"
$idx = 1
foreach ($p in $prio) {
    $lines += "$idx. $p"
    $idx += 1
}
$lines += ""
$lines += "## Operativer Plan"
$lines += "1. Täglich: revenue_manual_fallback.ps1 -NoMirror"
$lines += "2. Nach jedem Lauf: Doctor + Go/No-Go prüfen"
$lines += "3. Wöchentlich: diesen Review neu erzeugen"

$lines | Set-Content -Encoding UTF8 $outPath
Write-Host $outPath
Write-Host "Nächste Schritte:"
Write-Host "1) Weekly-Review lesen"
Write-Host "2) Prioritäten im Week-Board nachziehen"
