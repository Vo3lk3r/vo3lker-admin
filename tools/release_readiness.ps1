[CmdletBinding()]
param(
  [string]$PythonExe = "python",
  [string]$KpiPath = "reports/kpi_snapshot_weekly.json"
)

$ErrorActionPreference = "Stop"
& $PythonExe tools/release_readiness.py --kpi $KpiPath --out reports/release_readiness.json
exit $LASTEXITCODE
