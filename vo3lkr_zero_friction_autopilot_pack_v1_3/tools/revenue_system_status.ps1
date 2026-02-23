param(
    [string]$ReportDir = "reports\revenue_engine"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

$date = Get-Date -Format "yyyy-MM-dd"
$reportRoot = Join-Path $repoRoot $ReportDir
$historyRoot = Join-Path $reportRoot "history"
New-Item -ItemType Directory -Force -Path $reportRoot | Out-Null
New-Item -ItemType Directory -Force -Path $historyRoot | Out-Null

$statusPath = Join-Path $reportRoot ($date + "__status_revenue_de.md")
$gatePath = Join-Path $reportRoot ($date + "__gate_check_de.md")
$doctorPath = Join-Path $reportRoot ($date + "__doctor_de.md")
$morningPath = Join-Path $reportRoot ($date + "__morning_brief_de.md")
$eveningPath = Join-Path $reportRoot ($date + "__evening_wrap_de.md")
$handoverPath = Join-Path $reportRoot ($date + "__handover_de.md")
$weeklyPath = Join-Path $historyRoot "weekly_review_de.md"
$historyPath = Join-Path $historyRoot "revenue_history.jsonl"
$outPath = Join-Path $reportRoot ($date + "__system_status_de.md")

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

function FileState([string]$path) {
    if (-not (Test-Path $path)) { return "FEHLT" }
    $item = Get-Item $path -ErrorAction SilentlyContinue
    if (-not $item) { return "FEHLT" }
    if ($item.Length -le 0) { return "LEER" }
    return "OK"
}

$decision = Get-LineValue $gatePath "- Entscheidung:"
$risk = Get-LineValue $statusPath "- Risiko:"
$health = Get-LineValue $doctorPath "- Health:"
$trend = Get-LineValue $weeklyPath "- Trend:"
$nextStep = Get-LineValue $statusPath "- Nächster Schritt:"

$checks = @(
    @{ name = "Status"; path = $statusPath },
    @{ name = "Gate"; path = $gatePath },
    @{ name = "Doctor"; path = $doctorPath },
    @{ name = "Morning Brief"; path = $morningPath },
    @{ name = "Evening Wrap"; path = $eveningPath },
    @{ name = "Handover"; path = $handoverPath },
    @{ name = "Weekly Review"; path = $weeklyPath },
    @{ name = "History"; path = $historyPath }
)

$okCount = 0
$rows = @()
foreach ($c in $checks) {
    $state = FileState $c.path
    if ($state -eq "OK") { $okCount += 1 }
    $rows += @{ name = $c.name; state = $state; path = $c.path }
}

$overall = "GELB"
if ($okCount -eq $checks.Count -and $health -eq "GRUEN") { $overall = "GRUEN" }
elseif ($okCount -le 4) { $overall = "ROT" }

$lines = @()
$lines += "# System Status – Revenue Engine (DE) – $date"
$lines += "Zeit: $(Get-Date -Format 'HH:mm:ss')"
$lines += ""
$lines += "## Gesamtbild"
$lines += "- Zustand: **$overall**"
$lines += "- Entscheidung: **$decision**"
$lines += "- Risiko: **$risk**"
$lines += "- Health: **$health**"
$lines += "- Trend: **$trend**"
$lines += "- Nächster Schritt: $nextStep"
$lines += ""
$lines += "## Artefakt-Status"
foreach ($r in $rows) {
    $lines += "- $($r.state): $($r.name)"
}
$lines += ""
$lines += "## Hinweise"
$lines += "- SAFE MODE bleibt aktiv."
$lines += "- Kein Publish ohne explizite Freigabe."
$lines += "- Keine finanziellen Aktionen."

$lines | Set-Content -Encoding UTF8 $outPath

Write-Host $outPath
Write-Host "Nächste Schritte:"
Write-Host "1) System-Status lesen"
Write-Host "2) Falls GELB/ROT, fehlende Artefakte nachziehen"
