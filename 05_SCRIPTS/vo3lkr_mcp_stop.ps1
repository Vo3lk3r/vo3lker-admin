param()

$ErrorActionPreference = "Stop"
$root = "C:\Users\volke\Vo3lk3r"
$logDir = Join-Path $root "01_CORE\mcp\logs"
$statusScript = Join-Path $root "01_CORE\mcp\mcp_healthcheck.py"

if (-not (Test-Path $logDir)) {
  Write-Host "No MCP log directory found."
  exit 0
}

$stopped = @()
$notRunning = @()

Get-ChildItem -Path $logDir -Filter "*.pid" | ForEach-Object {
  $name = $_.BaseName
  try {
    $pid = [int](Get-Content -Raw $_.FullName).Trim()
    $proc = Get-Process -Id $pid -ErrorAction Stop
    Stop-Process -Id $proc.Id -Force -ErrorAction Stop
    Remove-Item $_.FullName -Force
    $stopped += "$name (pid=$pid)"
  }
  catch {
    Remove-Item $_.FullName -Force -ErrorAction SilentlyContinue
    $notRunning += "$name"
  }
}

python $statusScript --write-status | Out-Null

Write-Host "MCP stop complete"
Write-Host "Stopped:" ($stopped -join ", ")
Write-Host "Not running:" ($notRunning -join ", ")
