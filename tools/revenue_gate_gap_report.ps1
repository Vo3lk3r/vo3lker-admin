param(
    [string]$DocsDir = "vo3lkr_zero_friction_autopilot_pack_v1_3/docs/revenue_engine"
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$docs = Join-Path $root $DocsDir

$files = @(
    @{ Name = "Risk"; Path = (Join-Path $docs "RISK_REGISTER_DE.md") },
    @{ Name = "DueDiligence"; Path = (Join-Path $docs "DIGISTORE24_DUE_DILIGENCE_DE.md") },
    @{ Name = "Review"; Path = (Join-Path $docs "REVIEW_CHECKLIST_DE.md") }
)

Write-Host "Gate Gap Report (DE)"
Write-Host "Stand: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"

foreach ($f in $files) {
    if (-not (Test-Path $f.Path)) {
        Write-Host "[$($f.Name)] Datei fehlt: $($f.Path)"
        continue
    }

    $lines = Get-Content $f.Path
    $open = @($lines | Where-Object { $_ -match "^\s*-\s*\[ \]" })
    $closed = @($lines | Where-Object { $_ -match "^\s*-\s*\[[xX]\]" })

    Write-Host ""
    Write-Host "[$($f.Name)]"
    Write-Host "Offen: $($open.Count)"
    Write-Host "Geschlossen: $($closed.Count)"

    if ($open.Count -gt 0) {
        Write-Host "Top offene Punkte:"
        $open | Select-Object -First 8 | ForEach-Object { Write-Host $_ }
    } else {
        Write-Host "Keine offenen Checkboxen."
    }
}

Write-Host ""
Write-Host "Naechste Schritte:"
Write-Host "1) Offene Punkte zuerst in Risk schliessen."
Write-Host "2) Danach Due Diligence finalisieren."
Write-Host "3) Dann Review-Checkliste komplett abhaken."
