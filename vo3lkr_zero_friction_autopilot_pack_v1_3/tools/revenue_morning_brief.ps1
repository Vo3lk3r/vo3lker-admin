param(
    [string]$MirrorPath = "C:\Users\volke\Desktop\Info für GPT",
    [switch]$NoMirror
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

$date = Get-Date -Format "yyyy-MM-dd"
$reportRoot = Join-Path $repoRoot "reports\revenue_engine"
$historyRoot = Join-Path $reportRoot "history"
New-Item -ItemType Directory -Force -Path $reportRoot | Out-Null
New-Item -ItemType Directory -Force -Path $historyRoot | Out-Null

$gatePath = Join-Path $reportRoot ($date + "__gate_check_de.md")
$statusPath = Join-Path $reportRoot ($date + "__status_revenue_de.md")
$doctorPath = Join-Path $reportRoot ($date + "__doctor_de.md")
$weeklyPath = Join-Path $historyRoot "weekly_review_de.md"
$briefPath = Join-Path $reportRoot ($date + "__morning_brief_de.md")

function Get-LineValue([string]$path, [string]$prefix) {
    if (-not (Test-Path $path)) { return "n/a" }
    foreach ($line in (Get-Content $path -Encoding UTF8)) {
        $l = $line.Trim()
        if ($l.StartsWith($prefix)) {
            return $l.Substring($prefix.Length).Trim().Replace("**", "")
        }
    }
    return "n/a"
}

function Get-TopList([string]$path, [string]$sectionHeader, [int]$maxItems = 3) {
    if (-not (Test-Path $path)) { return @() }
    $lines = Get-Content $path -Encoding UTF8
    $collect = $false
    $items = @()
    foreach ($line in $lines) {
        $trim = $line.Trim()
        if ($trim -eq $sectionHeader) {
            $collect = $true
            continue
        }
        if ($collect -and $trim.StartsWith("## ")) { break }
        if ($collect -and $trim -match "^\d+\.\s+") {
            $items += $trim
            if ($items.Count -ge $maxItems) { break }
        }
    }
    return $items
}

$decision = Get-LineValue $gatePath "- Entscheidung:"
$risk = Get-LineValue $statusPath "- Risiko:"
$nextStep = Get-LineValue $statusPath "- Nächster Schritt:"
$health = Get-LineValue $doctorPath "- Health:"
$trend = Get-LineValue $weeklyPath "- Trend:"

$priorities = Get-TopList $weeklyPath "## Top-Prioritäten (nächste 7 Tage)" 3
if ($priorities.Count -eq 0) {
    $priorities = @(
        "1. Due Diligence manuell fertigstellen.",
        "2. Review-Checklisten vollständig abhaken.",
        "3. Go/No-Go erneut ausführen."
    )
}

$lines = @()
$lines += "# Morning Brief – Revenue Engine (DE) – $date"
$lines += "Zeit: $(Get-Date -Format 'HH:mm:ss')"
$lines += ""
$lines += "## Kurzstatus"
$lines += "- Entscheidung: **$decision**"
$lines += "- Risiko: **$risk**"
$lines += "- Health (Doctor): **$health**"
$lines += "- Trend (Weekly): **$trend**"
$lines += ""
$lines += "## Fokus heute"
$lines += "- Nächster Schritt: $nextStep"
$lines += ""
$lines += "## Top 3 Prioritäten"
$lines += $priorities
$lines += ""
$lines += "## Safety Reminder"
$lines += "- Kein Publish ohne explizite Freigabe."
$lines += "- Keine finanziellen Aktionen."
$lines += "- SAFE MODE bleibt aktiv."

$lines | Set-Content -Encoding UTF8 $briefPath

if (-not $NoMirror) {
    try {
        New-Item -ItemType Directory -Force -Path $MirrorPath | Out-Null
        Copy-Item $briefPath (Join-Path $MirrorPath ($date + "__morning_brief_de.md")) -Force
    } catch {
        Write-Warning "[revenue-brief] Spiegelung fehlgeschlagen."
    }
}

Write-Host $briefPath
Write-Host "Nächste Schritte:"
Write-Host "1) Morning Brief lesen"
Write-Host "2) Top 3 Prioritäten umsetzen"
