param(
  [int]$TimeoutSeconds = 60
)

$ErrorActionPreference = 'Stop'

$env:VO3LK3R_TEST_MODE = '1'
$env:VO3LK3R_SMOKE_TEST = '1'
$env:VO3LK3R_SECRET_BACKEND = 'stub'

Write-Host "[INFO] Running smoke tests with timeout=${TimeoutSeconds}s" -ForegroundColor Cyan
pytest tests/smoke -q --timeout=$TimeoutSeconds --timeout-method=thread
