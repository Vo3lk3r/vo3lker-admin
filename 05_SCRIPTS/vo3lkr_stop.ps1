param()

$ErrorActionPreference = "Stop"

$root = Resolve-Path (Join-Path $PSScriptRoot "..")
$logFile = Join-Path $root "01_CORE\monitoring\logs\system.log"
$pidFiles = @(
  (Join-Path $root "01_CORE\monitoring\logs\monitoring.pid"),
  (Join-Path $root "01_CORE\monitoring\logs\civilization.pid")
)

foreach ($pidFile in $pidFiles) {
  if (-not (Test-Path $pidFile)) { continue }
  $pidRaw = (Get-Content -Path $pidFile -Raw).Trim()
  if ($pidRaw -match "^[0-9]+$") {
    $proc = Get-Process -Id ([int]$pidRaw) -ErrorAction SilentlyContinue
    if ($null -ne $proc) {
      Stop-Process -Id ([int]$pidRaw) -Force
    }
  }
  Remove-Item -Path $pidFile -Force -ErrorAction SilentlyContinue
}

$entry = @{
  time = (Get-Date).ToUniversalTime().ToString("o")
  event = "superboot_stop"
  payload = @{ status = "stopped" }
} | ConvertTo-Json -Compress
Add-Content -Path $logFile -Value $entry -Encoding utf8

Write-Output "VO3LK3R stop: services stopped."
