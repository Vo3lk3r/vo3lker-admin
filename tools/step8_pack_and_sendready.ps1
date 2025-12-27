param(
  [string]$WeekStamp = "",
  [string]$Recipient = "Jobcenter",
  [string]$Subject = "Wochenbericht – Dokumentation eigenständiger Tätigkeit",
  [string]$SenderName = "Jan Völker"
)

$ErrorActionPreference = "Stop"

function EnsureDir($p) { if (-not (Test-Path $p)) { New-Item -ItemType Directory -Force -Path $p | Out-Null } }

$repo = (git rev-parse --show-toplevel).Trim()
Set-Location $repo

$weeklyRoot = Join-Path $repo "reports\weekly"
if (-not (Test-Path $weeklyRoot)) { throw "Weekly root not found: $weeklyRoot" }

if (-not $WeekStamp) {
  $latest = Get-ChildItem $weeklyRoot -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
  if (-not $latest) { throw "No weekly folders found in $weeklyRoot" }
  $WeekStamp = $latest.Name
}

$weekDir = Join-Path $weeklyRoot $WeekStamp
if (-not (Test-Path $weekDir)) { throw "Weekly folder not found: $weekDir" }

$logDir = Join-Path $repo "output\task_logs"
EnsureDir $logDir
$log = Join-Path $logDir ("step8_" + $WeekStamp + ".log")

"=== STEP8 START $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ===" | Add-Content -Encoding UTF8 $log
"Repo: $repo" | Add-Content -Encoding UTF8 $log
"WeekStamp: $WeekStamp" | Add-Content -Encoding UTF8 $log

# 1) Build Behördenpaket
try {
  if (Test-Path ".\tools\behoerdenpaket_jobcenter.ps1") {
    & pwsh -NoProfile -ExecutionPolicy Bypass -File .\tools\behoerdenpaket_jobcenter.ps1 -WeekStamp $WeekStamp *>> $log
  }
  else {
    & pwsh -NoProfile -ExecutionPolicy Bypass -File .\tools\behoerdenpaket.ps1 -WeekStamp $WeekStamp -Recipient $Recipient -Subject $Subject -SenderName $SenderName *>> $log
  }
}
catch {
  "behoerdenpaket threw: $($_.Exception.Message)" | Add-Content -Encoding UTF8 $log
}

# 2) Ensure ZIP exists (manual zip if needed)
$zip = Get-ChildItem $weekDir -Filter "BEHOERDENPAKET_*.zip" -ErrorAction SilentlyContinue |
Sort-Object LastWriteTime -Descending | Select-Object -First 1

if (-not $zip) {
  $bpDir = Join-Path $weekDir "behoerdenpaket"
  if (Test-Path $bpDir) {
    $dst = Join-Path $weekDir ("BEHOERDENPAKET_" + $WeekStamp + ".zip")
    try {
      Compress-Archive -Path (Join-Path $bpDir "*") -DestinationPath $dst -Force
      $zip = Get-Item $dst
      "Manual ZIP created: $($zip.Name)" | Add-Content -Encoding UTF8 $log
    }
    catch {
      "Manual ZIP failed: $($_.Exception.Message)" | Add-Content -Encoding UTF8 $log
    }
  }
  else {
    "No behoerdenpaket folder found; cannot zip manually." | Add-Content -Encoding UTF8 $log
  }
}
else {
  "ZIP present: $($zip.Name)" | Add-Content -Encoding UTF8 $log
}

# 3) SEND_READY (only if zip exists)
if ($zip -and (Test-Path ".\tools\send_ready.ps1")) {
  try {
    & pwsh -NoProfile -ExecutionPolicy Bypass -File .\tools\send_ready.ps1 -WeekStamp $WeekStamp -Subject $Subject -SenderName $SenderName *>> $log
  }
  catch {
    "send_ready threw: $($_.Exception.Message)" | Add-Content -Encoding UTF8 $log
  }
}
elseif (-not (Test-Path ".\tools\send_ready.ps1")) {
  "send_ready.ps1 missing; skipped." | Add-Content -Encoding UTF8 $log
}
else {
  "No Behördenpaket ZIP; SEND_READY skipped." | Add-Content -Encoding UTF8 $log
}

# 4) Summary
$sendDir = Join-Path $weekDir "SEND_READY"
"--- RESULT ---" | Add-Content -Encoding UTF8 $log
("ZIP: " + ($(if ($zip) { $zip.Name }else { "<missing>" }))) | Add-Content -Encoding UTF8 $log
("SEND_READY: " + ($(if (Test-Path $sendDir) { "ok" }else { "missing" }))) | Add-Content -Encoding UTF8 $log
"=== STEP8 END ===" | Add-Content -Encoding UTF8 $log

Write-Host "`nSTEP8 done."
Write-Host "WeekDir: $weekDir"
Write-Host "Log: $log"
if (Test-Path $sendDir) { Get-ChildItem $sendDir | Format-Table Name, Length, LastWriteTime -AutoSize }
