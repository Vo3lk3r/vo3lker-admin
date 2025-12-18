# VO3LK3R SUPPORTPACK (Repo-Root)
# Collects git context + latest statepack + summaries into a zip for support/debug.

param(
  # Optionally run the repo gate before packing.
  [switch]$Verify,
  [switch]$Smoke,
  [switch]$BuildStatepack,
  [switch]$CI
)

$ErrorActionPreference = "Stop"

$ts = Get-Date -Format "yyyy-MM-dd_HHmmss"
$root = (Resolve-Path ".\").Path

$exportsDir = Join-Path $root "exports"
New-Item -ItemType Directory -Force -Path $exportsDir | Out-Null

$packDir = Join-Path $exportsDir "supportpack_$ts"
New-Item -ItemType Directory -Force -Path $packDir | Out-Null

function _Find-LatestStatepack([string]$ExportsDir) {
  return Get-ChildItem $ExportsDir -Filter "VO3LK3R_STATEPACK_*.zip" -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
}

# --- Optional verify/gate ---
if ($Verify -or $BuildStatepack) {
  $vo3lkr = Join-Path $root 'vo3lkr.ps1'
  if (-not (Test-Path -LiteralPath $vo3lkr)) {
    throw "vo3lkr.ps1 not found at: $vo3lkr"
  }

  $invoke = @{ Command = 'verify' }
  if ($Smoke) { $invoke.Smoke = $true }
  if (-not $BuildStatepack) { $invoke.SkipStatepack = $true }
  if ($CI) { $invoke.CI = $true }

  $pretty = @('verify')
  if ($Smoke) { $pretty += '-Smoke' }
  if (-not $BuildStatepack) { $pretty += '-SkipStatepack' }
  if ($CI) { $pretty += '-CI' }

  Write-Host "[SUPPORTPACK] Running gate: pwsh ./vo3lkr.ps1 $($pretty -join ' ')" -ForegroundColor Cyan
  & $vo3lkr @invoke
}

# --- Git context (was ist der Stand?) ---
@(
  "Timestamp: $ts"
  "RepoRoot:  $root"
  "Head:      $(git rev-parse HEAD)"
  "Branch:    $(git branch --show-current)"
) | Set-Content -Encoding utf8 (Join-Path $packDir "SUPPORT_INFO.txt")

git status -sb | Set-Content -Encoding utf8 (Join-Path $packDir "GIT_STATUS.txt")
git log -n 30 --oneline --decorate | Set-Content -Encoding utf8 (Join-Path $packDir "GIT_LOG_LAST30.txt")
git remote -v | Set-Content -Encoding utf8 (Join-Path $packDir "GIT_REMOTES.txt")

git diff | Set-Content -Encoding utf8 (Join-Path $packDir "GIT_DIFF.txt")

git diff --stat | Set-Content -Encoding utf8 (Join-Path $packDir "GIT_DIFF_STAT.txt")

# --- Latest Statepack (single source snapshot) ---
$statepack = _Find-LatestStatepack -ExportsDir $exportsDir
if (-not $statepack) { throw "Kein VO3LK3R_STATEPACK_*.zip gefunden (exports/). Erzeuge zuerst einen Statepack." }
Copy-Item -LiteralPath $statepack.FullName -Destination $packDir -Force

# --- Summaries (Verify/Smoke/Autopilot) ---
$maybe = @(
  (Join-Path $root "output\VERIFY_SUMMARY.json"),
  (Join-Path $root "output\SMOKE_SUMMARY.json")
)
foreach ($p in $maybe) {
  if (Test-Path -LiteralPath $p) {
    Copy-Item -LiteralPath $p -Destination $packDir -Force
  }
}

# Autopilot summary (json or md)
$autoJson = Get-ChildItem (Join-Path $root "output") -Filter "AUTOPILOT_SUMMARY_*.json" -ErrorAction SilentlyContinue |
  Sort-Object LastWriteTime -Descending | Select-Object -First 1
if ($autoJson) {
  Copy-Item -LiteralPath $autoJson.FullName -Destination $packDir -Force
}
$autoMd = Get-ChildItem (Join-Path $root "output") -Filter "AUTOPILOT_SUMMARY_*.md" -ErrorAction SilentlyContinue |
  Sort-Object LastWriteTime -Descending | Select-Object -First 1
if ($autoMd) {
  Copy-Item -LiteralPath $autoMd.FullName -Destination $packDir -Force
}

# --- Latest daily folder (optional, newest) ---
$daily = Get-ChildItem (Join-Path $root "output\daily") -Directory -ErrorAction SilentlyContinue |
  Sort-Object LastWriteTime -Descending | Select-Object -First 1
if ($daily) {
  Copy-Item -LiteralPath $daily.FullName -Destination (Join-Path $packDir "daily_latest") -Recurse -Force
}

# --- Config template (tracked SSOT) ---
$cfgTpl = Join-Path $root "01_SYSTEM\base\CONNECTOR_CONFIG.template.json"
if (Test-Path -LiteralPath $cfgTpl) {
  Copy-Item -LiteralPath $cfgTpl -Destination $packDir -Force
}

# ZIP it
$zipPath = Join-Path $exportsDir "VO3LK3R_SUPPORTPACK_$ts.zip"
Compress-Archive -Path (Join-Path $packDir "*") -DestinationPath $zipPath -Force
Write-Host "SUPPORTPACK erstellt: $zipPath"
