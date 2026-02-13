param(
  [string]$OutDir = "output/autopilot/docker_health",
  [switch]$IncludeComposePs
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
Write-Output "docker_health_summary=$summaryJson"
if ($summary.ok) { exit 0 } else { exit 2 }
