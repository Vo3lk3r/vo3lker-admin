[CmdletBinding()]
param(
  [Parameter(Mandatory = $true)]
  [ValidateSet("baseline", "hardened-soft", "hardened-strict")]
  [string]$Mode,

  [string]$PythonExe = "python",
  [string]$Base = "origin/main",
  [string]$Head = "HEAD",
  [switch]$DryRun
)

$ErrorActionPreference = "Stop"

function Invoke-Step {
  param(
    [Parameter(Mandatory = $true)][string]$Name,
    [Parameter(Mandatory = $true)][scriptblock]$Action
  )

  Write-Host ""
  Write-Host "== $Name ==" -ForegroundColor Cyan
  if ($DryRun) {
    Write-Host "[DRY-RUN] Skipped"
    return
  }
  & $Action
  if ($LASTEXITCODE -ne 0) {
    throw "Step failed: $Name (exit $LASTEXITCODE)"
  }
}

switch ($Mode) {
  "baseline" {
    Invoke-Step -Name "Apply profile baseline" -Action {
      & $PythonExe tools/apply_check_profile.py --profile baseline
    }
    Invoke-Step -Name "Run quality gate (non-strict)" -Action {
      & $PythonExe tools/quality_gate.py --config config/check_rollout.json --base $Base --head $Head --out reports/quality_gate
    }
    Invoke-Step -Name "Branch policy audit (baseline)" -Action {
      & $PythonExe tools/branch_protection_report.py --policy config/branch_protection_policy.json --profile baseline --out reports/branch_protection_report_baseline.json
    }
  }

  "hardened-soft" {
    Invoke-Step -Name "Apply profile hardened" -Action {
      & $PythonExe tools/apply_check_profile.py --profile hardened
    }
    Invoke-Step -Name "Run quality gate (non-strict)" -Action {
      & $PythonExe tools/quality_gate.py --config config/check_rollout.json --base $Base --head $Head --out reports/quality_gate
    }
    Invoke-Step -Name "Branch policy audit (hardened)" -Action {
      & $PythonExe tools/branch_protection_report.py --policy config/branch_protection_policy.json --profile hardened --out reports/branch_protection_report_hardened.json
    }
  }

  "hardened-strict" {
    Invoke-Step -Name "Activate hardened strict sequence" -Action {
      & $PythonExe tools/activate_hardened_strict.py --base $Base --head $Head --python $PythonExe
    }
  }
}

Write-Host ""
Write-Host "[OK] Launch sequence finished: $Mode" -ForegroundColor Green
