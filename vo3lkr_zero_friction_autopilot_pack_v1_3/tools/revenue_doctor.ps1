param(
    [string]$ReportDir = "reports\revenue_engine"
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

function Get-DocValue([string]$path, [string]$prefix) {
    if (-not (Test-Path $path)) { return "" }
    $text = Get-Content -Raw -Encoding UTF8 $path
    foreach ($line in ($text -split "`r?`n")) {
        $l = $line.Trim()
        if ($l.StartsWith($prefix)) {
            return $l.Substring($prefix.Length).Trim().Replace("**", "")
        }
    }
    return ""
}

$today = Get-Date -Format "yyyy-MM-dd"
$reportRoot = Join-Path $repoRoot $ReportDir
New-Item -ItemType Directory -Force -Path $reportRoot | Out-Null
$doctorPath = Join-Path $reportRoot ($today + "__doctor_de.md")

$required = @(
    "docs\REVENUE_ENGINE_SAFE_MODE_DE.md",
    "docs\revenue_engine\OPERATIONS_RUNBOOK_DE.md",
    "docs\revenue_engine\REVIEW_CHECKLIST_DE.md",
    "docs\revenue_engine\DIGISTORE24_DUE_DILIGENCE_DE.md",
    "docs\revenue_engine\GO_NO_GO_UPLOAD_DE.md",
    "tools\revenue_safe_run_once.ps1",
    "tools\revenue_manual_fallback.ps1",
    "tools\revenue_gate_check.ps1",
    "tools\revenue_review_apply.ps1",
    "tools\revenue_topic_to_script.py"
)

$checks = @()
foreach ($rel in $required) {
    $ok = Test-NonEmptyFile (Join-Path $repoRoot $rel)
    $checks += [ordered]@{ name = "Datei: $rel"; ok = $ok }
}

$panic = Test-Path (Join-Path $repoRoot "REVENUE_OFF")
$lock = Test-Path (Join-Path $repoRoot "REVENUE_LOCK")
$approval = Test-Path (Join-Path $repoRoot "REVENUE_APPROVED")

$gateFile = Join-Path $reportRoot ($today + "__gate_check_de.md")
$statusFile = Join-Path $reportRoot ($today + "__status_revenue_de.md")
$historyFile = Join-Path $reportRoot "history\revenue_history.jsonl"
$weeklyFile = Join-Path $reportRoot "history\weekly_summary_de.md"

$checks += [ordered]@{ name = "Tagesreport Gate vorhanden"; ok = (Test-NonEmptyFile $gateFile) }
$checks += [ordered]@{ name = "Tagesreport Status vorhanden"; ok = (Test-NonEmptyFile $statusFile) }
$checks += [ordered]@{ name = "History JSONL vorhanden"; ok = (Test-NonEmptyFile $historyFile) }
$checks += [ordered]@{ name = "Weekly Summary vorhanden"; ok = (Test-NonEmptyFile $weeklyFile) }

$decision = Get-DocValue (Join-Path $repoRoot "docs\revenue_engine\GO_NO_GO_UPLOAD_DE.md") "- Entscheidung:"
$risk = Get-DocValue $statusFile "- Risiko:"

$failed = @($checks | Where-Object { -not $_.ok }).Count
$total = @($checks).Count
$health = if ($failed -eq 0 -and -not $lock -and -not $panic) { "GRUEN" } elseif ($failed -le 2) { "GELB" } else { "ROT" }

$out = @()
$out += "# Revenue Doctor Bericht (DE) – $today"
$out += "Zeit: $(Get-Date -Format 'HH:mm:ss')"
$out += ""
$out += "## Gesamtstatus"
$out += "- Health: **$health**"
$out += "- Checks OK: $($total - $failed)/$total"
$out += "- Panikdatei (REVENUE_OFF): $panic"
$out += "- Lockdatei (REVENUE_LOCK): $lock"
$out += "- Freigabedatei (REVENUE_APPROVED): $approval"
$out += "- Entscheidung (Go/No-Go): $decision"
$out += "- Risiko (Tagesstatus): $risk"
$out += ""
$out += "## Einzelchecks"
foreach ($c in $checks) {
    $mark = if ($c.ok) { "OK" } else { "FEHLT" }
    $out += "- ${mark}: $($c.name)"
}
$out += ""
$out += "## Nächste Schritte"
if ($panic) {
    $out += "1. REVENUE_OFF nur entfernen, wenn SAFE-Lauf wieder erlaubt ist."
}
if ($lock) {
    $out += "1. Laufstatus prüfen und ggf. REVENUE_LOCK bereinigen."
}
if ($failed -gt 0) {
    $out += "1. Fehlende Dateien/Reports erzeugen."
}
if (-not $approval) {
    $out += "1. Ohne REVENUE_APPROVED bleibt Go/No-Go standardmäßig NO-GO."
}
$out += "2. Danach revenue_safe_run_once.ps1 erneut ausführen."

$out | Set-Content -Encoding UTF8 $doctorPath

Write-Host $doctorPath
Write-Host "Health: $health ($($total - $failed)/$total)"
Write-Host "Nächste Schritte:"
Write-Host "1) Doctor-Bericht lesen"
Write-Host "2) Offene Punkte schließen"
