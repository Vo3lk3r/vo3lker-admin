param(
    [string]$ReportDir = "reports\revenue_engine"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

$date = Get-Date -Format "yyyy-MM-dd"
$statusPath = Join-Path $repoRoot (Join-Path $ReportDir ($date + "__status_revenue_de.md"))
$gatePath = Join-Path $repoRoot (Join-Path $ReportDir ($date + "__gate_check_de.md"))

if (-not (Test-Path $statusPath)) {
    throw "Statusdatei fehlt: $statusPath"
}
if (-not (Test-Path $gatePath)) {
    throw "Gate-Report fehlt: $gatePath"
}

$statusText = Get-Content $statusPath -Raw -Encoding UTF8
$gateText = Get-Content $gatePath -Raw -Encoding UTF8

function Get-LineValue([string]$text, [string]$prefix) {
    foreach ($line in ($text -split "`r?`n")) {
        if ($line.Trim().StartsWith($prefix)) {
            return $line.Trim().Substring($prefix.Length).Trim()
        }
    }
    return ""
}

$pipeline = Get-LineValue $statusText "- Pipeline:"
$funnel = Get-LineValue $statusText "- Funnel:"
$digistore = Get-LineValue $statusText "- Digistore24:"
$risk = (Get-LineValue $statusText "- Risiko:").Replace("**", "").Trim()
$nextStep = Get-LineValue $statusText "- Nächster Schritt:"

$decision = ""
foreach ($line in ($gateText -split "`r?`n")) {
    if ($line.Trim().StartsWith("- Entscheidung:")) {
        $decision = $line.Split(":", 2)[1].Replace("**", "").Trim()
        break
    }
}

$historyDir = Join-Path $repoRoot (Join-Path $ReportDir "history")
New-Item -ItemType Directory -Force -Path $historyDir | Out-Null
$historyJsonl = Join-Path $historyDir "revenue_history.jsonl"
$weeklyMd = Join-Path $historyDir "weekly_summary_de.md"

$entry = [ordered]@{
    date = $date
    timestamp = (Get-Date).ToString("s")
    decision = $decision
    risk = $risk
    pipeline = $pipeline
    funnel = $funnel
    digistore = $digistore
    next_step = $nextStep
}
$entryLine = $entry | ConvertTo-Json -Compress

$existing = @()
if (Test-Path $historyJsonl) {
    $existing = Get-Content $historyJsonl -Encoding UTF8
}

$filtered = @()
foreach ($line in $existing) {
    if (-not $line) { continue }
    try {
        $obj = $line | ConvertFrom-Json
        if ($obj.date -ne $date) {
            $filtered += $line
        }
    } catch {
        $filtered += $line
    }
}
$filtered += $entryLine
$filtered | Set-Content -Encoding UTF8 $historyJsonl

$items = @()
foreach ($line in (Get-Content $historyJsonl -Encoding UTF8)) {
    if (-not $line) { continue }
    try { $items += ($line | ConvertFrom-Json) } catch {}
}

$lines = @()
$lines += "# Weekly Summary – Revenue Engine (DE)"
$lines += "Stand: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
$lines += ""
$lines += "## Letzte Einträge"
$recent = $items | Sort-Object date -Descending | Select-Object -First 7
if ($recent.Count -eq 0) {
    $lines += "- Keine Einträge vorhanden."
} else {
    foreach ($r in $recent) {
        $lines += "- $($r.date): Entscheidung $($r.decision), Risiko $($r.risk)"
        $lines += "  Pipeline: $($r.pipeline)"
        $lines += "  Nächster Schritt: $($r.next_step)"
    }
}
$lines += ""
$lines += "## Trend"
$noGo = @($items | Where-Object { $_.decision -eq "NO-GO" }).Count
$go = @($items | Where-Object { $_.decision -eq "GO" }).Count
$lines += "- GO: $go"
$lines += "- NO-GO: $noGo"
$lines += "- Gesamt: $($items.Count)"
$lines += ""
$lines += "## Nächste Schritte"
$lines += "1. Offene Due-Diligence Punkte schließen."
$lines += "2. Review-Checklisten finalisieren."
$lines += "3. Gate erneut laufen lassen."

$lines | Set-Content -Encoding UTF8 $weeklyMd

Write-Host $historyJsonl
Write-Host $weeklyMd
Write-Host "Nächste Schritte:"
Write-Host "1) Verlauf prüfen"
Write-Host "2) Bei Tageslauf erneut ausführen"
