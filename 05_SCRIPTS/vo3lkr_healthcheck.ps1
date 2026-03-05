param()

$ErrorActionPreference = "Stop"

$root = Resolve-Path (Join-Path $PSScriptRoot "..")
$requiredDirs = @(
  "00_INBOX",
  "01_SYSTEM",
  "02_PROJECTS",
  "03_ARCHIVE",
  "04_OUTPUT",
  "05_SCRIPTS",
  "01_CORE",
  "01_CORE\monitoring",
  "01_CORE\governor",
  "01_CORE\queue",
  "01_CORE\runners",
  "01_CORE\trust",
  "01_CORE\monitoring\logs"
)

$requiredFiles = @(
  "01_CORE\monitoring\README.md",
  "01_CORE\monitoring\module_config.json",
  "01_CORE\queue\README.md",
  "01_CORE\queue\module_config.json",
  "01_CORE\governor\README.md",
  "01_CORE\governor\module_config.json",
  "01_CORE\runners\README.md",
  "01_CORE\runners\module_config.json",
  "01_CORE\trust\README.md",
  "01_CORE\trust\module_config.json",
  "01_CORE\monitoring\telemetry_server.py",
  "05_SCRIPTS\vo3lkr_start.ps1",
  "05_SCRIPTS\vo3lkr_stop.ps1",
  "05_SCRIPTS\vo3lkr_healthcheck.ps1"
)

$missing = @()
foreach ($d in $requiredDirs) {
  $path = Join-Path $root $d
  if (-not (Test-Path $path -PathType Container)) { $missing += $d }
}
foreach ($f in $requiredFiles) {
  $path = Join-Path $root $f
  if (-not (Test-Path $path -PathType Leaf)) { $missing += $f }
}

$logFile = Join-Path $root "01_CORE\monitoring\logs\system.log"
if ($missing.Count -eq 0) {
  $entry = @{
    time = (Get-Date).ToUniversalTime().ToString("o")
    event = "superboot_healthcheck"
    payload = @{ result = "PASS"; missing = @() }
  } | ConvertTo-Json -Compress
  Add-Content -Path $logFile -Value $entry -Encoding utf8
  Write-Output "PASS"
  Write-Output "SYSTEM STATUS OK"
  exit 0
}

$entry = @{
  time = (Get-Date).ToUniversalTime().ToString("o")
  event = "superboot_healthcheck"
  payload = @{ result = "FAIL"; missing = $missing }
} | ConvertTo-Json -Compress
Add-Content -Path $logFile -Value $entry -Encoding utf8
Write-Output "FAIL"
Write-Output ("MISSING: " + ($missing -join ", "))
Write-Output "SYSTEM STATUS FAIL"
exit 1
