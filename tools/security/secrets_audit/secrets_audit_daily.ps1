param(
  [string[]]$Roots = @("$env:USERPROFILE\Desktop", "$env:USERPROFILE\Documents", "$env:USERPROFILE\Downloads", (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path),
  [string]$OutDir = "$PSScriptRoot\reports",
  [switch]$SkipLive
)

$ErrorActionPreference = "Stop"

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

$scanScript = Join-Path $PSScriptRoot "scan_secrets.ps1"
$liveScript = Join-Path $PSScriptRoot "test_secrets.py"

if (!(Test-Path -LiteralPath $scanScript)) { throw "Missing script: $scanScript" }
if (!(Test-Path -LiteralPath $liveScript)) { throw "Missing script: $liveScript" }

function Get-LatestByPattern([string]$Dir, [string]$Pattern) {
  $f = Get-ChildItem -LiteralPath $Dir -File -Filter $Pattern -ErrorAction SilentlyContinue |
    Sort-Object Name -Descending |
    Select-Object -First 1
  if ($f) { return $f.FullName }
  return ""
}

function Get-NewByPatternSince([string]$Dir, [string]$Pattern, [datetime]$SinceLocalTime) {
  $f = Get-ChildItem -LiteralPath $Dir -File -Filter $Pattern -ErrorAction SilentlyContinue |
    Where-Object { $_.LastWriteTime -ge $SinceLocalTime } |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1
  if ($f) { return $f.FullName }
  return ""
}

$startedAt = (Get-Date).ToString("o")
$runStart = Get-Date

# 1) Pattern scanner (direct invocation keeps string[] binding stable)
& $scanScript -Roots $Roots -OutDir $OutDir
$scanExit = $LASTEXITCODE
$scanFindings = Get-NewByPatternSince -Dir $OutDir -Pattern "*__secrets_findings.json" -SinceLocalTime $runStart
$scanIndex = Get-NewByPatternSince -Dir $OutDir -Pattern "*__secrets_index.json" -SinceLocalTime $runStart
$scanStatus = Get-NewByPatternSince -Dir $OutDir -Pattern "*__secrets_status.json" -SinceLocalTime $runStart
if (-not $scanFindings) { $scanFindings = Get-LatestByPattern -Dir $OutDir -Pattern "*__secrets_findings.json" }
if (-not $scanIndex) { $scanIndex = Get-LatestByPattern -Dir $OutDir -Pattern "*__secrets_index.json" }
if (-not $scanStatus) { $scanStatus = Get-LatestByPattern -Dir $OutDir -Pattern "*__secrets_status.json" }

# 2) Live checks (optional)
$liveExit = 0
$liveStatus = ""
if (-not $SkipLive) {
  $py = Join-Path (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path ".venv\Scripts\python.exe"
  if (-not (Test-Path -LiteralPath $py)) { $py = "python" }
  & $py $liveScript
  $liveExit = $LASTEXITCODE
  $liveStatus = Get-NewByPatternSince -Dir $OutDir -Pattern "*__secrets_status.json" -SinceLocalTime $runStart
  if (-not $liveStatus) { $liveStatus = Get-LatestByPattern -Dir $OutDir -Pattern "*__secrets_status.json" }
}

$summary = [pscustomobject]@{
  timestamp_utc = (Get-Date).ToUniversalTime().ToString("o")
  started_at    = $startedAt
  finished_at   = (Get-Date).ToString("o")
  scan = [pscustomobject]@{
    exit_code     = $scanExit
    status_file   = $scanStatus
    findings_file = $scanFindings
    index_file    = $scanIndex
    pass          = ($scanExit -eq 0)
  }
  live = [pscustomobject]@{
    skipped     = [bool]$SkipLive
    exit_code   = $liveExit
    status_file = $liveStatus
    pass        = if ($SkipLive) { $null } else { $liveExit -eq 0 }
  }
}

$summaryPath = Join-Path $OutDir ("{0:yyyy-MM-dd__HHmmss}__secrets_daily_status.json" -f (Get-Date))
$summary | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $summaryPath -Encoding UTF8

# Stable pointer for downstream systems.
$latestPointer = Join-Path $OutDir "LATEST_SECRETS_STATUS_PATH.txt"
$preferred = if ($liveStatus) { $liveStatus } else { $scanStatus }
if ($preferred) {
  Set-Content -LiteralPath $latestPointer -Value $preferred -Encoding UTF8
}

Write-Host "DAILY_SUMMARY=$summaryPath"
if ($preferred) { Write-Host "LATEST_STATUS_POINTER=$latestPointer" }
Write-Host "SCAN_EXIT=$scanExit LIVE_EXIT=$liveExit"

if ($scanExit -ne 0) { exit 10 }
if (-not $SkipLive -and $liveExit -ne 0) { exit 10 }
exit 0
