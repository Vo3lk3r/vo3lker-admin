param(
    [switch]$NoMirror
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

$panicFile = Join-Path $repoRoot "REVENUE_OFF"
$lockFile = Join-Path $repoRoot "REVENUE_LOCK"

if (Test-Path $panicFile) {
    Write-Warning "[revenue-fallback] Panikdatei gefunden: REVENUE_OFF. Lauf wird beendet."
    Write-Host "Nächste Schritte:"
    Write-Host "1) REVENUE_OFF entfernen, wenn du fortsetzen willst"
    Write-Host "2) Danach erneut starten"
    exit 0
}

if (Test-Path $lockFile) {
    Write-Warning "[revenue-fallback] Lock aktiv: REVENUE_LOCK. Doppelstart wird verhindert."
    Write-Host "Nächste Schritte:"
    Write-Host "1) Prüfen, ob ein Lauf noch aktiv ist"
    Write-Host "2) Lock-Datei manuell entfernen, falls Lauf hängt"
    exit 1
}

try {
    Set-Content -Encoding UTF8 $lockFile ("locked_at=" + (Get-Date -Format "s"))
    Write-Host "[revenue-fallback] Starte SAFE-One-Run..."
    if ($NoMirror) {
        pwsh -File .\tools\revenue_safe_run_once.ps1 -NoMirror | Out-Host
    } else {
        pwsh -File .\tools\revenue_safe_run_once.ps1 | Out-Host
    }
    Write-Host "[revenue-fallback] Lauf erfolgreich beendet."
}
finally {
    if (Test-Path $lockFile) {
        Remove-Item $lockFile -Force -ErrorAction SilentlyContinue
    }
}

Write-Host "[revenue-fallback] Starte finale Doctor-Diagnose (nach Lock-Entfernung)..."
pwsh -File .\tools\revenue_doctor.ps1 | Out-Host

Write-Host "[revenue-fallback] Starte Weekly-Review..."
pwsh -File .\tools\revenue_weekly_review.ps1 | Out-Host

Write-Host "[revenue-fallback] Starte Morning Brief..."
if ($NoMirror) {
    pwsh -File .\tools\revenue_morning_brief.ps1 -NoMirror | Out-Host
} else {
    pwsh -File .\tools\revenue_morning_brief.ps1 | Out-Host
}

Write-Host "[revenue-fallback] Starte Evening Wrap..."
if ($NoMirror) {
    pwsh -File .\tools\revenue_evening_wrap.ps1 -NoMirror | Out-Host
} else {
    pwsh -File .\tools\revenue_evening_wrap.ps1 | Out-Host
}

Write-Host "Nächste Schritte:"
Write-Host "1) Gate-/Statusreport prüfen"
Write-Host "2) Doctor-Bericht prüfen"
Write-Host "3) Weekly-Review prüfen"
Write-Host "4) Morning Brief prüfen"
Write-Host "5) Evening Wrap prüfen"
Write-Host "6) Offene Due-Diligence und Reviews schließen"
