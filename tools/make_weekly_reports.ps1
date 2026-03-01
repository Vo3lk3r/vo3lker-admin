[CmdletBinding()]
param(
  [Parameter(Mandatory = $true)]
  [string]$PeriodStart,
  [Parameter(Mandatory = $true)]
  [string]$PeriodEnd,
  [string]$PythonExe = "python"
)

$ErrorActionPreference = "Stop"

Write-Host "1/3 Build KPI snapshot..."
& $PythonExe tools/build_kpi_snapshot.py `
  --period-start $PeriodStart `
  --period-end $PeriodEnd `
  --out reports/kpi_snapshot_weekly.json
if ($LASTEXITCODE -ne 0) { throw "build_kpi_snapshot failed" }

Write-Host "2/3 Render weekly scorecard..."
& $PythonExe tools/render_scorecard.py `
  --input reports/kpi_snapshot_weekly.json `
  --out reports/weekly_scorecard.md
if ($LASTEXITCODE -ne 0) { throw "render_scorecard failed" }

Write-Host "3/3 Render leadership update..."
& $PythonExe tools/render_leadership_update.py `
  --input reports/kpi_snapshot_weekly.json `
  --out reports/leadership_weekly_update.md
if ($LASTEXITCODE -ne 0) { throw "render_leadership_update failed" }

Write-Host ""
Write-Host "Done. Generated:"
Write-Host " - reports/kpi_snapshot_weekly.json"
Write-Host " - reports/weekly_scorecard.md"
Write-Host " - reports/leadership_weekly_update.md"
