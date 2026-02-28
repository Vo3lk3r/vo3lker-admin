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

$statusPath = Join-Path $reportRoot ($date + "__status_revenue_de.md")
$gatePath = Join-Path $reportRoot ($date + "__gate_check_de.md")
$doctorPath = Join-Path $reportRoot ($date + "__doctor_de.md")
$weeklyPath = Join-Path $historyRoot "weekly_review_de.md"
$outPath = Join-Path $reportRoot ($date + "__evening_wrap_de.md")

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

$decision = Get-LineValue $gatePath "- Entscheidung:"
$risk = Get-LineValue $statusPath "- Risiko:"
$nextStep = Get-LineValue $statusPath "- Nächster Schritt:"
$health = Get-LineValue $doctorPath "- Health:"
$trend = Get-LineValue $weeklyPath "- Trend:"

$done = @()
if ($health -ne "n/a") { $done += "Doctor-Bericht liegt vor ($health)." }
if ($decision -ne "n/a") { $done += "Go/No-Go ist gesetzt ($decision)." }
if ($trend -ne "n/a") { $done += "Weekly-Review vorhanden (Trend: $trend)." }
if ($done.Count -eq 0) { $done += "Keine validen Tagesartefakte gefunden." }

$blockers = @()
if ($decision -eq "NO-GO") { $blockers += "Go/No-Go steht auf NO-GO." }
if ($risk -eq "MED" -or $risk -eq "HIGH") { $blockers += "Risiko bleibt auf $risk." }
if (-not (Test-Path (Join-Path $repoRoot "REVENUE_APPROVED"))) {
    $blockers += "Freigabedatei REVENUE_APPROVED fehlt."
}
if ($blockers.Count -eq 0) { $blockers += "Keine kritischen Blocker erkannt." }

$tomorrow = @(
    "Due Diligence manuell abschließen.",
    "Review-Checkliste vollständig abhaken.",
    "Fallback-Lauf erneut starten und Entscheidung prüfen."
)

$lines = @()
$lines += "# Evening Wrap – Revenue Engine (DE) – $date"
$lines += "Zeit: $(Get-Date -Format 'HH:mm:ss')"
$lines += ""
$lines += "## Ergebnis des Tages"
$lines += "- Entscheidung: **$decision**"
$lines += "- Risiko: **$risk**"
$lines += "- Health: **$health**"
$lines += "- Nächster Schritt: $nextStep"
$lines += ""
$lines += "## Done"
foreach ($item in $done) { $lines += "- $item" }
$lines += ""
$lines += "## Blocker"
foreach ($item in $blockers) { $lines += "- $item" }
$lines += ""
$lines += "## Plan für morgen"
$idx = 1
foreach ($item in $tomorrow) {
    $lines += "$idx. $item"
    $idx += 1
}
$lines += ""
$lines += "## Safety Reminder"
$lines += "- Kein Publish ohne explizite Freigabe."
$lines += "- Keine finanziellen Aktionen."
$lines += "- SAFE MODE bleibt aktiv."

$lines | Set-Content -Encoding UTF8 $outPath

if (-not $NoMirror) {
    try {
        New-Item -ItemType Directory -Force -Path $MirrorPath | Out-Null
        Copy-Item $outPath (Join-Path $MirrorPath ($date + "__evening_wrap_de.md")) -Force
    } catch {
        Write-Warning "[revenue-evening] Spiegelung fehlgeschlagen."
    }
}

Write-Host $outPath
Write-Host "Nächste Schritte:"
Write-Host "1) Evening Wrap lesen"
Write-Host "2) Plan für morgen priorisieren"
