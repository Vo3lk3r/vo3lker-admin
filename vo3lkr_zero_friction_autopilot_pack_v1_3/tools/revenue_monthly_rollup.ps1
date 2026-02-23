param(
    [string]$ReportDir = "reports\revenue_engine\history",
    [int]$WindowDays = 30
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

$historyPath = Join-Path $repoRoot (Join-Path $ReportDir "revenue_history.jsonl")
$monthKey = Get-Date -Format "yyyy-MM"
$outPath = Join-Path $repoRoot (Join-Path $ReportDir ($monthKey + "__monthly_rollup_de.md"))

New-Item -ItemType Directory -Force -Path (Split-Path -Parent $historyPath) | Out-Null

$entries = @()
if (Test-Path $historyPath) {
    foreach ($line in (Get-Content $historyPath -Encoding UTF8)) {
        if (-not $line) { continue }
        try { $entries += ($line | ConvertFrom-Json) } catch {}
    }
}

$cutoff = (Get-Date).Date.AddDays(-1 * $WindowDays)
$window = @(
    $entries | Where-Object {
        try {
            [datetime]$_.date -ge $cutoff
        } catch {
            $false
        }
    } | Sort-Object date
)

$count = $window.Count
$go = @($window | Where-Object { $_.decision -like "GO*" }).Count
$noGo = @($window | Where-Object { $_.decision -eq "NO-GO" }).Count
$low = @($window | Where-Object { $_.risk -eq "LOW" }).Count
$med = @($window | Where-Object { $_.risk -eq "MED" }).Count
$high = @($window | Where-Object { $_.risk -eq "HIGH" }).Count

$trend = "stabil"
if ($high -gt 0) { $trend = "kritisch" }
elseif ($count -ge 7 -and $noGo -ge ($count * 0.8)) { $trend = "blockiert" }
elseif ($go -gt 0 -and $noGo -lt $go) { $trend = "verbessert" }

$last = $null
if ($count -gt 0) { $last = $window[-1] }

$priorities = @()
if ($high -gt 0) { $priorities += "HIGH-Risiken priorisiert schließen (Claims/Compliance/Due Diligence)." }
if ($noGo -gt 0) { $priorities += "NO-GO Ursachen strukturiert abbauen (Review + Due Diligence + Freigabe)." }
if (-not (Test-Path (Join-Path $repoRoot "REVENUE_APPROVED"))) {
    $priorities += "Freigabe weiter bewusst geschlossen halten, bis alle Gates sauber erfüllt sind."
}
if ($priorities.Count -eq 0) {
    $priorities += "SAFE-MODE stabil halten und Qualität der Reviews erhöhen."
}

$lines = @()
$lines += "# Monthly Rollup – Revenue Engine (DE) – $monthKey"
$lines += "Zeit: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
$lines += "Fenster: letzte $WindowDays Tage"
$lines += ""
$lines += "## Kennzahlen"
$lines += "- Einträge: $count"
$lines += "- GO: $go"
$lines += "- NO-GO: $noGo"
$lines += "- LOW: $low"
$lines += "- MED: $med"
$lines += "- HIGH: $high"
$lines += "- Trend: **$trend**"
$lines += ""

if ($last) {
    $lines += "## Letzter Stand"
    $lines += "- Datum: $($last.date)"
    $lines += "- Entscheidung: $($last.decision)"
    $lines += "- Risiko: $($last.risk)"
    $lines += "- Nächster Schritt: $($last.next_step)"
    $lines += ""
}

$lines += "## Top Prioritäten (30 Tage)"
$idx = 1
foreach ($p in $priorities) {
    $lines += "$idx. $p"
    $idx += 1
}
$lines += ""
$lines += "## Empfohlener Modus"
$lines += "- SAFE MODE aktiv lassen."
$lines += "- Kein Publish ohne explizite Freigabe."
$lines += "- Keine finanziellen Aktionen."

$lines | Set-Content -Encoding UTF8 $outPath

Write-Host $outPath
Write-Host "Nächste Schritte:"
Write-Host "1) Monthly Rollup lesen"
Write-Host "2) Prioritäten in Wochenplan übernehmen"
