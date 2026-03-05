param()

$ErrorActionPreference = "Stop"

$sandboxRoot = "C:\Users\volke\Vo3lk3r"
$policyFile = Join-Path $sandboxRoot "01_CORE\guardian\guardian_policy.json"
$allowlistFile = Join-Path $sandboxRoot "01_CORE\guardian\action_allowlist.json"
$reportFile = Join-Path $sandboxRoot "01_CORE\guardian\logs\preflight_report.json"

New-Item -ItemType Directory -Force -Path (Split-Path -Parent $reportFile) | Out-Null

$report = [ordered]@{
  time = (Get-Date).ToUniversalTime().ToString("o")
  sandbox_root = $sandboxRoot
  cwd = (Get-Location).Path
  checks = @()
  status = "allow"
  reason = "ok"
}

function Add-Check {
  param(
    [string]$Name,
    [bool]$Passed,
    [string]$Detail
  )
  $report.checks += [ordered]@{
    name = $Name
    passed = $Passed
    detail = $Detail
  }
}

try {
  $cwdResolved = (Resolve-Path ".").Path
  $insideSandbox = $cwdResolved.StartsWith($sandboxRoot, [System.StringComparison]::OrdinalIgnoreCase)
  Add-Check -Name "sandbox_cwd" -Passed $insideSandbox -Detail $cwdResolved
  if (-not $insideSandbox) {
    $report.status = "block"
    $report.reason = "cwd_outside_sandbox"
    throw "Current directory is outside sandbox root."
  }

  $policyExists = Test-Path $policyFile -PathType Leaf
  Add-Check -Name "policy_exists" -Passed $policyExists -Detail $policyFile
  if (-not $policyExists) {
    $report.status = "block"
    $report.reason = "missing_guardian_policy"
    throw "guardian_policy.json missing."
  }

  $allowlistExists = Test-Path $allowlistFile -PathType Leaf
  Add-Check -Name "allowlist_exists" -Passed $allowlistExists -Detail $allowlistFile
  if (-not $allowlistExists) {
    $report.status = "block"
    $report.reason = "missing_action_allowlist"
    throw "action_allowlist.json missing."
  }

  $policy = Get-Content -Raw $policyFile | ConvertFrom-Json
  $protected = @($policy.protected_paths)
  if ($null -eq $protected) { $protected = @() }

  $gitCmd = Get-Command git -ErrorAction SilentlyContinue
  if ($null -eq $gitCmd) {
    Add-Check -Name "git_staged_protected_paths" -Passed $true -Detail "git_not_installed"
  } else {
    $gitInside = (& git rev-parse --is-inside-work-tree 2>$null)
    if ($LASTEXITCODE -ne 0 -or "$gitInside".Trim().ToLower() -ne "true") {
      Add-Check -Name "git_staged_protected_paths" -Passed $true -Detail "not_a_git_repo"
    } else {
      $staged = @(& git diff --cached --name-only)
      if ($LASTEXITCODE -ne 0) { $staged = @() }
      $targeted = @()

      foreach ($f in $staged) {
        $norm = "$f".Replace("/", "\")
        foreach ($p in $protected) {
          $pp = "$p"
          if ([string]::IsNullOrWhiteSpace($pp)) { continue }

          if ($pp.Contains("*")) {
            if ($norm -like $pp) { $targeted += $norm; break }
          } else {
            $exactMatch = $norm.Equals($pp, [System.StringComparison]::OrdinalIgnoreCase)
            $subPathMatch = $norm.StartsWith(($pp + "\"), [System.StringComparison]::OrdinalIgnoreCase)
            if ($exactMatch -or $subPathMatch) {
              $targeted += $norm
              break
            }
          }
        }
      }

      if ($targeted.Count -gt 0) {
        Add-Check -Name "git_staged_protected_paths" -Passed $false -Detail ("targeted=" + ($targeted -join ","))
        $report.status = "block"
        $report.reason = "protected_paths_staged"
        throw "Protected paths found in staged changes."
      } else {
        Add-Check -Name "git_staged_protected_paths" -Passed $true -Detail "none"
      }
    }
  }
}
catch {
  if ($report.status -eq "allow") {
    $report.status = "block"
    $report.reason = "preflight_error"
  }
  $report.error = $_.Exception.Message
}
finally {
  ($report | ConvertTo-Json -Depth 8) + "`n" | Set-Content -Path $reportFile -Encoding utf8
}

if ($report.status -eq "block") {
  Write-Output ("GUARDIAN PREFLIGHT: BLOCK - " + $report.reason)
  exit 1
}

Write-Output "GUARDIAN PREFLIGHT: ALLOW"
exit 0
