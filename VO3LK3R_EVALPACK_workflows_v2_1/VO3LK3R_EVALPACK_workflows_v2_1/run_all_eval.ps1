Param(
  [string]$ApiUrl = $env:API_URL,
  [string]$WorkflowId = "wf-001",
  [string]$In = "testcases.jsonl"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if (-not $ApiUrl) { $ApiUrl = "http://127.0.0.1:8000" }
$ApiUrl = $ApiUrl.TrimEnd("/")

Write-Host "API_URL=$ApiUrl"
Write-Host "WORKFLOW_ID=$WorkflowId"

try {
  $h = Invoke-RestMethod "$ApiUrl/health"
  Write-Host "Health status:" ($h.status)
} catch {
  Write-Warning "Health check failed: $($_.Exception.Message)"
}

# Optional auto-token step:
# If /execute requires Bearer and you have X_API_KEY_* set, create token_request.json and this will mint a token.
if (-not $env:AUTH_BEARER -and (Test-Path ".\token_request.json") -and $env:X_API_KEY_ID -and $env:X_API_KEY_SECRET) {
  Write-Host "AUTH_BEARER not set. Attempting to mint JWT via get_token.ps1..."
  .\get_token.ps1 -ApiUrl $ApiUrl -TokenRequestPath "token_request.json"
}

$env:API_URL = $ApiUrl

python .\collect_workflow_runs.py --in $In --out runs_raw.jsonl --workflow-id $WorkflowId
python .\normalize.py --in runs_raw.jsonl --out runs.jsonl
python .\run_eval.py --runs runs.jsonl --report report.json

Write-Host ""
Write-Host "Artifacts:"
Write-Host "  runs_raw.jsonl"
Write-Host "  runs.jsonl"
Write-Host "  report.json"
