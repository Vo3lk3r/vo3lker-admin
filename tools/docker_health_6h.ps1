param(
  [string]$OutDir = "output/autopilot/docker_health",
  [switch]$IncludeComposePs,
  [switch]$NotifyTelegram = $true
)

$ErrorActionPreference = "Stop"

$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..")).Path
Set-Location $repo

New-Item -ItemType Directory -Path $OutDir -Force | Out-Null
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"

$doctorJson = Join-Path $OutDir "doctor_$stamp.json"
$doctorMd = Join-Path $OutDir "doctor_$stamp.md"
$lintJson = Join-Path $OutDir "lint_$stamp.json"
$summaryJson = Join-Path $OutDir "summary_$stamp.json"
$latestSummaryJson = Join-Path $OutDir "latest_summary.json"
$notifyJson = Join-Path $OutDir "notify_$stamp.json"

function Get-LocalEnvValue {
  param([string]$Key)
  $v = [string](Get-Item -LiteralPath "Env:$Key" -ErrorAction SilentlyContinue).Value
  if (-not [string]::IsNullOrWhiteSpace($v)) { return $v.Trim() }
  $envFile = Join-Path $repo ".env"
  if (-not (Test-Path -LiteralPath $envFile)) { return "" }
  $line = Get-Content -LiteralPath $envFile | Where-Object { $_ -match "^\s*$Key\s*=" } | Select-Object -First 1
  if (-not $line) { return "" }
  $parts = $line -split "=", 2
  if ($parts.Count -lt 2) { return "" }
  return $parts[1].Trim().Trim("'`"")
}

$doctorArgs = @(
  "./tools/docker_desktop_doctor.ps1",
  "-OutJson", $doctorJson,
  "-OutMd", $doctorMd
)
if ($IncludeComposePs) { $doctorArgs += "-IncludeComposePs" }

& pwsh -NoProfile -ExecutionPolicy Bypass -File $doctorArgs[0] $doctorArgs[1..($doctorArgs.Length-1)]
$doctorExit = $LASTEXITCODE

& pwsh -NoProfile -ExecutionPolicy Bypass -File ./tools/docker_compose_lint.ps1 -OutJson $lintJson
$lintExit = $LASTEXITCODE

$doctor = @{}
$lint = @{}
if (Test-Path $doctorJson) { $doctor = Get-Content -LiteralPath $doctorJson -Raw | ConvertFrom-Json }
if (Test-Path $lintJson) { $lint = Get-Content -LiteralPath $lintJson -Raw | ConvertFrom-Json }

$summary = [ordered]@{
  timestamp_utc = (Get-Date).ToUniversalTime().ToString("o")
  ok = (($doctorExit -eq 0) -and ($lintExit -eq 0))
  doctor_exit = $doctorExit
  lint_exit = $lintExit
  doctor_ok = [bool]($doctor.ok)
  lint_ok = [bool]($lint.ok)
  doctor_failed_checks = @($doctor.failed_checks)
  lint_failed_checks = @(($lint.checks | Where-Object { -not $_.ok } | ForEach-Object { $_.name }))
  artifacts = [ordered]@{
    doctor_json = $doctorJson
    doctor_md = $doctorMd
    lint_json = $lintJson
  }
}

$summary | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $summaryJson -Encoding utf8
$summary | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $latestSummaryJson -Encoding utf8

$notifyStatus = [ordered]@{
  attempted = [bool]$NotifyTelegram
  sent = $false
  error = ""
}

if ($NotifyTelegram) {
  $token = Get-LocalEnvValue -Key "TELEGRAM_BOT_TOKEN"
  $chatId = Get-LocalEnvValue -Key "TELEGRAM_CHAT_ID"
  if ([string]::IsNullOrWhiteSpace($token) -or [string]::IsNullOrWhiteSpace($chatId)) {
    $notifyStatus.error = "telegram_env_missing"
  } else {
    $state = if ($summary.ok) { "OK" } else { "FAIL" }
    $emoji = if ($summary.ok) { "✅" } else { "❌" }
    $failed = @()
    $failed += @($summary.doctor_failed_checks)
    $failed += @($summary.lint_failed_checks)
    $failedText = if ($failed.Count -gt 0) { ($failed -join ", ") } else { "-" }
    $msg = @(
      "$emoji Docker Health $state",
      "Zeit: $($summary.timestamp_utc)",
      "Doctor: $($summary.doctor_ok) | Lint: $($summary.lint_ok)",
      "Failed checks: $failedText",
      "Summary: $summaryJson"
    ) -join "`n"

    try {
      $uri = "https://api.telegram.org/bot$token/sendMessage"
      $body = @{
        chat_id = $chatId
        text = $msg
      }
      Invoke-RestMethod -Method Post -Uri $uri -Body $body -ErrorAction Stop | Out-Null
      $notifyStatus.sent = $true
    }
    catch {
      $notifyStatus.error = $_.Exception.Message
    }
  }
}

$notifyStatus | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $notifyJson -Encoding utf8
Write-Output "docker_health_summary=$summaryJson"
Write-Output "docker_health_notify=$notifyJson"
if ($summary.ok) { exit 0 } else { exit 2 }
