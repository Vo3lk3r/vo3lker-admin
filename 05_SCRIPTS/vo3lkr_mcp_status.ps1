param()

$ErrorActionPreference = "Stop"
$root = "C:\Users\volke\Vo3lk3r"
$healthcheck = Join-Path $root "01_CORE\mcp\mcp_healthcheck.py"
$statusFile = Join-Path $root "01_CORE\mcp\logs\mcp_status.json"

python $healthcheck --write-status | Out-Null

if (-not (Test-Path $statusFile)) {
  throw "Status file not found: $statusFile"
}

$status = Get-Content -Raw $statusFile | ConvertFrom-Json
$status.servers |
  Select-Object name,category,status,server_running,port,port_active,tool_response,healthy |
  Format-Table -AutoSize

Write-Host "Generated:" $status.generated_at
Write-Host "Healthy:" "$($status.healthy_servers)/$($status.total_servers)"
