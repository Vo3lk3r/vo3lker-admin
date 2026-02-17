$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path -LiteralPath "$PSScriptRoot\..").Path
Set-Location -LiteralPath $repo
& "$repo\.venv\Scripts\python.exe" tools/dependency_cve_scan.py --json-out output/autopilot/dependency_cve_scan.json --md-out output/autopilot/dependency_cve_scan.md
exit $LASTEXITCODE
