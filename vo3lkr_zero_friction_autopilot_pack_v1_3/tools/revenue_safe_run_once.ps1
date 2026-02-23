param(
    [string]$MirrorPath = "C:\Users\volke\Desktop\Info für GPT",
    [switch]$NoMirror
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

$date = Get-Date -Format "yyyy-MM-dd"
$reportDir = Join-Path $repoRoot "reports\revenue_engine"
New-Item -ItemType Directory -Force -Path $reportDir | Out-Null

Write-Host "[revenue-safe] Schritt 1/4: Gate-Check ausführen..."
pwsh -File .\tools\revenue_gate_check.ps1 | Out-Host

Write-Host "[revenue-safe] Schritt 2/4: Tagesstatus schreiben..."
pwsh -File .\tools\revenue_daily_status.ps1 `
  -Risk MED `
  -Pipeline "Topic DONE, Script V1 READY_FOR_REVIEW, Script V2 READY_FOR_REVIEW, GateCheck NO-GO" `
  -Funnel "Beschreibungsvorlage bereit, echter Link nicht gesetzt" `
  -Digistore "Due Diligence offen, keine Freigabe" `
  -NextStep "Due Diligence manuell abschließen und Review-Checkliste komplett abhaken." | Out-Host

Write-Host "[revenue-safe] Schritt 3/5: Go/No-Go anwenden..."
pwsh -File .\tools\revenue_review_apply.ps1 | Out-Host

Write-Host "[revenue-safe] Schritt 4/5: Verlauf aktualisieren..."
pwsh -File .\tools\revenue_append_history.ps1 | Out-Host

if (-not $NoMirror) {
    Write-Host "[revenue-safe] Schritt 5/5: Spiegelung versuchen..."
    try {
        New-Item -ItemType Directory -Force -Path $MirrorPath | Out-Null

        $files = @(
            (Join-Path $reportDir ($date + "__gate_check_de.md")),
            (Join-Path $reportDir ($date + "__status_revenue_de.md")),
            (Join-Path $reportDir "history\weekly_summary_de.md"),
            (Join-Path $reportDir "history\revenue_history.jsonl"),
            (Join-Path $repoRoot "docs\revenue_engine\GO_NO_GO_UPLOAD_DE.md"),
            (Join-Path $repoRoot "docs\revenue_engine\WEEK_EXECUTION_BOARD_DE.md")
        )

        foreach ($src in $files) {
            if (Test-Path $src) {
                $dst = Join-Path $MirrorPath ([System.IO.Path]::GetFileName($src))
                try {
                    Copy-Item $src $dst -Force -ErrorAction Stop
                } catch {
                    Write-Warning "[revenue-safe] Konnte nicht kopieren: $dst"
                }
            }
        }
    } catch {
        Write-Warning "[revenue-safe] Spiegelung fehlgeschlagen (Ordnerzugriff)."
    }
}

Write-Host "[revenue-safe] Fertig."
Write-Host "Nächste Schritte:"
Write-Host "1) Gate-Report prüfen: reports\revenue_engine\$date`__gate_check_de.md"
Write-Host "2) Status prüfen: reports\revenue_engine\$date`__status_revenue_de.md"
Write-Host "3) Offene manuelle Punkte schließen (Due Diligence + Reviews)"
