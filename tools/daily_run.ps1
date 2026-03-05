param(
  [switch]$IncludeNewTask,
  [string]$RunTaskPath,
  [switch]$DryRun,
  [string[]]$HealthcheckIgnoreWarn = @("git_uncommitted")
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $repoRoot

function Get-InboxTaskCount {
  $inbox = Join-Path $repoRoot "01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1\tasks\inbox"
  if (-not (Test-Path -LiteralPath $inbox)) { return 0 }
  $files = Get-ChildItem -LiteralPath $inbox -File -ErrorAction SilentlyContinue |
    Where-Object { $_.Extension -in @(".yaml", ".yml") }
  return @($files).Count
}

function Invoke-Step {
  param(
    [Parameter(Mandatory = $true)][string]$Name,
    [Parameter(Mandatory = $true)][string]$Path,
    [string[]]$Args = @()
  )

  $cmdLine = "$Path $($Args -join ' ')".Trim()
  Write-Host ""
  Write-Host "==> $Name" -ForegroundColor Cyan
  Write-Host "    $cmdLine"

  if ($DryRun) {
    return
  }

  $resolvedPath = (Resolve-Path -LiteralPath $Path).Path
  Push-Location $repoRoot
  try {
    & pwsh -NoProfile -ExecutionPolicy Bypass -File $resolvedPath @Args
  } finally {
    Pop-Location
  }

  if ($LASTEXITCODE -gt 1) {
    throw "Step failed: $Name (exit code $LASTEXITCODE)"
  }
  if ($LASTEXITCODE -eq 1) {
    Write-Warning "Step warning: $Name (exit code 1)"
  }
}

$steps = @(
  @{ Name = "Healthcheck Hardened"; Path = ".\run_healthcheck_hardened.ps1"; Args = @("-IgnoreWarnChecks") + $HealthcheckIgnoreWarn },
  @{ Name = "Repo Guardian Preflight"; Path = ".\tools\repo_guardian\repo_guardian.ps1"; Args = @("-Mode", "preflight") },
  @{ Name = "OpenAI GPT-5.4 Migration Preflight"; Path = ".\run_openai_migration_preflight.ps1"; Args = @() },
  @{ Name = "Runner Self Test"; Path = ".\01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1\scripts\self_test.ps1"; Args = @() },
  @{ Name = "Generate Dashboard"; Path = ".\01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1\scripts\generate_dashboard.ps1"; Args = @() },
  @{ Name = "Ops Doctor"; Path = ".\01_CORE\ops\vo3lkr_doctor.ps1"; Args = @() },
  @{ Name = "Policy Preflight"; Path = ".\01_CORE\ops\vo3lkr_policy_preflight.ps1"; Args = @() }
)

$runnerSteps = @(
  @{ Name = "Run Latest Safe Dashboard"; Path = ".\01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1\scripts\run_latest_safe.ps1"; Args = @("-Dashboard") },
  @{ Name = "Run Latest"; Path = ".\01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1\scripts\run_latest.ps1"; Args = @() }
)

if ($IncludeNewTask) {
  $steps += @{ Name = "Create New Task"; Path = ".\01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1\scripts\new_task.ps1"; Args = @() }
}

if ($RunTaskPath) {
  $steps += @{ Name = "Run Specific Task"; Path = ".\01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1\scripts\run.ps1"; Args = @($RunTaskPath) }
}

Write-Host "VO3LK3R Daily Run"
Write-Host "Repo: $repoRoot"
Write-Host "DryRun: $DryRun"
Write-Host "IncludeNewTask: $IncludeNewTask"
Write-Host "RunTaskPath: $RunTaskPath"
Write-Host "HealthcheckIgnoreWarn: $($HealthcheckIgnoreWarn -join ', ')"

$inboxTaskCount = Get-InboxTaskCount
Write-Host "InboxTaskCount: $inboxTaskCount"

if ($inboxTaskCount -ge 2) {
  $steps = $steps[0..3] + $runnerSteps + $steps[4..($steps.Count - 1)]
}
elseif ($inboxTaskCount -eq 1) {
  $steps = $steps[0..3] + @($runnerSteps[0]) + $steps[4..($steps.Count - 1)]
  Write-Warning "Only one inbox task found; 'Run Latest' step will be skipped."
}
else {
  Write-Warning "No inbox tasks found; runner execution steps will be skipped."
}

foreach ($step in $steps) {
  Invoke-Step -Name $step.Name -Path $step.Path -Args $step.Args
}

Write-Host ""
Write-Host "Daily run completed." -ForegroundColor Green
