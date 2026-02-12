<#
.SYNOPSIS
Create one-click morning digest from overnight autopilot outputs.
#>
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$RepoRoot = (Resolve-Path -LiteralPath "$PSScriptRoot\..").Path
$out = Join-Path $RepoRoot "output\autopilot\morning_digest.md"
$overnight = Join-Path $RepoRoot "output\autopilot\overnight_report.json"
$quality = Join-Path $RepoRoot "output\autopilot\quality_regression.json"
$latest = Join-Path $RepoRoot "output\autopilot\master\latest.json"

$ov = $(if (Test-Path $overnight) { Get-Content $overnight -Raw | ConvertFrom-Json } else { $null })
$q = $(if (Test-Path $quality) { Get-Content $quality -Raw | ConvertFrom-Json } else { $null })
$l = $(if (Test-Path $latest) { Get-Content $latest -Raw | ConvertFrom-Json } else { $null })

$md = @"
# Morning Digest
- generated: $(Get-Date -Format o)
- latest_run: $($l.run_id)
- latest_mode: $($l.mode)
- latest_status: $($l.status)
- recommendation: $($l.recommendation)

## Overnight
- run_id: $($ov.latest_run_id)
- status: $($ov.latest_status)
- ok_steps: $($ov.ok_steps)
- failed_steps: $($ov.failed_steps)

## Quality
- runs: $($q.runs)
- pass_rate: $($q.pass_rate)
- avg_quality_score: $($q.avg_quality_score)
- degraded: $($q.degraded)
- top_fail_reasons: $($q.top_fail_reasons -join ', ')
"@

Set-Content -LiteralPath $out -Value $md -Encoding utf8
Write-Host "morning_digest=$out"
