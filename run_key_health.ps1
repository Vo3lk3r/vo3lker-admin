[CmdletBinding()]
param(
  [string]$EnvPath = "C:\Users\volke\Vo3lk3r\01_SYSTEM\SECRETS\clean\.env",
  [switch]$Json
)

$ErrorActionPreference = "Stop"

$scriptPath = Join-Path $PSScriptRoot "tools\healthcheck\key_health_and_notify.ps1"
if (-not (Test-Path -LiteralPath $scriptPath -PathType Leaf)) {
  throw "Missing script: $scriptPath"
}

function Get-LatestKeyHealthReportPath {
  $outDir = Join-Path $PSScriptRoot "tools\healthcheck\out"
  if (-not (Test-Path -LiteralPath $outDir -PathType Container)) {
    return $null
  }
  $latest = Get-ChildItem -LiteralPath $outDir -Filter "key_health_*.json" -File | Sort-Object LastWriteTime -Descending | Select-Object -First 1
  if ($latest) {
    return $latest.FullName
  }
  return $null
}

function Write-KeyHealthSummary {
  param(
    [bool]$Ok,
    [int]$GithubStatus,
    [int]$OpenAIStatus,
    [int]$TelegramStatus,
    [string]$ReportPath,
    [string]$Mode,
    [string]$Reason = ""
  )

  if ($Json) {
    [pscustomobject]@{
      ok = $Ok
      github_status = $GithubStatus
      openai_status = $OpenAIStatus
      telegram_status = $TelegramStatus
      report_path = $ReportPath
      mode = $Mode
      reason = $Reason
    } | ConvertTo-Json -Depth 10
    return
  }

  Write-Host ("OK={0}  GH={1} OA={2} TG={3}" -f $Ok, $GithubStatus, $OpenAIStatus, $TelegramStatus)
  if (-not [string]::IsNullOrWhiteSpace($Mode)) {
    Write-Host ("Mode: {0}" -f $Mode)
  }
  if (-not [string]::IsNullOrWhiteSpace($Reason)) {
    Write-Host ("Reason: {0}" -f $Reason)
  }
  if (-not [string]::IsNullOrWhiteSpace($ReportPath)) {
    Write-Host ("Report: {0}" -f $ReportPath)
  }
}

try {
  $output = & pwsh -NoProfile -ExecutionPolicy Bypass -File $scriptPath -EnvPath $EnvPath 2>&1
  $exitCode = if ($null -ne $LASTEXITCODE) { [int]$LASTEXITCODE } else { 0 }
  $outputLines = @($output | ForEach-Object { $_.ToString() })
  if ($exitCode -ne 0) {
    $joined = ($outputLines -join "`n")
    $latestReport = Get-LatestKeyHealthReportPath
    if (($joined -match 'Access .* denied' -or $joined -match 'Zugriff' -or $joined -match 'Unauthorized') -and $latestReport) {
      $payload = Get-Content -LiteralPath $latestReport -Raw | ConvertFrom-Json -Depth 20
      $statuses = $payload.status
      $ok = ($payload.ok -eq $true)
      $gh = if ($statuses.github -as [int]) { [int]$statuses.github } else { -1 }
      $oa = if ($statuses.openai -as [int]) { [int]$statuses.openai } else { -1 }
      $tg = if ($statuses.telegram -as [int]) { [int]$statuses.telegram } else { -1 }
      Write-KeyHealthSummary -Ok $ok -GithubStatus $gh -OpenAIStatus $oa -TelegramStatus $tg -ReportPath $latestReport -Mode "cached_report" -Reason "env_access_denied"
      exit 0
    }
  }
  if ($Json) {
    $ok = $false
    $gh = -1
    $oa = -1
    $tg = -1
    $report = ""
    foreach ($line in $outputLines) {
      if ($line -match 'OK=(True|False)\s+GH=([-\d]+)\s+OA=([-\d]+)\s+TG=([-\d]+)') {
        $ok = ($matches[1] -eq "True")
        $gh = [int]$matches[2]
        $oa = [int]$matches[3]
        $tg = [int]$matches[4]
      } elseif ($line -match '^Report:\s+(.+)$') {
        $report = $matches[1].Trim()
      }
    }
    Write-KeyHealthSummary -Ok $ok -GithubStatus $gh -OpenAIStatus $oa -TelegramStatus $tg -ReportPath $report -Mode "live"
  } else {
    $outputLines | ForEach-Object { Write-Host $_ }
  }
  exit $exitCode
} catch {
  $message = $_.Exception.Message
  $latestReport = Get-LatestKeyHealthReportPath
  if (($message -match 'Access .* denied' -or $message -match 'Zugriff' -or $message -match 'Unauthorized') -and $latestReport) {
    try {
      $payload = Get-Content -LiteralPath $latestReport -Raw | ConvertFrom-Json -Depth 20
      $statuses = $payload.status
      $ok = ($payload.ok -eq $true)
      $gh = if ($statuses.github -as [int]) { [int]$statuses.github } else { -1 }
      $oa = if ($statuses.openai -as [int]) { [int]$statuses.openai } else { -1 }
      $tg = if ($statuses.telegram -as [int]) { [int]$statuses.telegram } else { -1 }
      Write-KeyHealthSummary -Ok $ok -GithubStatus $gh -OpenAIStatus $oa -TelegramStatus $tg -ReportPath $latestReport -Mode "cached_report" -Reason "env_access_denied"
      exit 0
    } catch {
    }
  }
  throw
}
