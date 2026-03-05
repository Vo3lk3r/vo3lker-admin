param(
  [Parameter(Mandatory = $true)][string]$Action,
  [string]$Root = "C:\Users\volke\Vo3lk3r",
  [string]$TaskId = "",
  [string]$NetworkToken = "",
  [string]$ApprovalToken = "",
  [string[]]$AllowPaths = @()
)

$ErrorActionPreference = "Stop"

function Resolve-FullPath {
  param([Parameter(Mandatory = $true)][string]$Path)
  return [System.IO.Path]::GetFullPath($Path).TrimEnd('\\')
}

function Test-PathUnderOrEqual {
  param(
    [Parameter(Mandatory = $true)][string]$Path,
    [Parameter(Mandatory = $true)][string]$BasePath
  )

  if (-not $Path.StartsWith($BasePath, [System.StringComparison]::OrdinalIgnoreCase)) {
    return $false
  }
  if ($Path.Length -eq $BasePath.Length) {
    return $true
  }
  return $Path[$BasePath.Length] -eq '\'
}

function Get-ActionPolicy {
  param([string]$ActionName)

  $map = @{
    preflight = @{ network = $false; destructive = $false; allow = @() }
    snapshot_dryrun = @{ network = $false; destructive = $false; allow = @("05_BACKUP") }
    snapshot_apply = @{ network = $false; destructive = $false; allow = @("05_BACKUP") }
    rotate_dryrun = @{ network = $false; destructive = $false; allow = @("05_BACKUP") }
    rotate_apply = @{ network = $false; destructive = $true; allow = @("05_BACKUP") }
    backup_daily_apply = @{ network = $false; destructive = $true; allow = @("05_BACKUP") }
    restore_test_dryrun = @{ network = $false; destructive = $false; allow = @("04_OUTPUT") }
    restore_test_apply = @{ network = $false; destructive = $false; allow = @("04_OUTPUT") }
    doctor = @{ network = $false; destructive = $false; allow = @("01_CORE","04_OUTPUT") }
    build_dashboard = @{ network = $false; destructive = $false; allow = @("01_CORE\control_center_v5","06_REGISTRY","04_OUTPUT\logs") }
    network_example = @{ network = $true; destructive = $false; allow = @() }
  }

  if ($map.ContainsKey($ActionName)) { return $map[$ActionName] }
  return @{ network = $false; destructive = $false; allow = @() }
}

$allowedRoot = Resolve-FullPath -Path "C:\Users\volke\Vo3lk3r"
$rootFull = Resolve-FullPath -Path $Root

$policyJsonPath = Join-Path $allowedRoot "01_SYSTEM\POLICY.json"
$policy = $null
if (Test-Path -LiteralPath $policyJsonPath) {
  try { $policy = Get-Content -LiteralPath $policyJsonPath -Raw | ConvertFrom-Json } catch { $policy = $null }
}

if (-not $TaskId) { $TaskId = "task_" + (Get-Date -Format "yyyyMMdd_HHmmss") }

$actionPolicy = Get-ActionPolicy -ActionName $Action
$needsNetwork = [bool]$actionPolicy.network
$needsDestructive = [bool]$actionPolicy.destructive
$requiredAllow = @($actionPolicy.allow)

$checks = New-Object System.Collections.Generic.List[object]

$rootOk = (Test-Path -LiteralPath $rootFull) -and ($rootFull -eq $allowedRoot)
$checks.Add([pscustomobject]@{ name = "root"; ok = $rootOk; detail = if ($rootOk) { "root_ok" } else { "outside_root_or_missing" } }) | Out-Null

$secretsPath = Resolve-FullPath -Path (Join-Path $allowedRoot "01_SYSTEM\SECRETS")
$allowPathsOk = $true
$allowDetail = "allowlist_ok"
foreach ($p in $AllowPaths) {
  if ([string]::IsNullOrWhiteSpace($p)) { continue }
  $candidate = Resolve-FullPath -Path $p
  if (-not (Test-PathUnderOrEqual -Path $candidate -BasePath $allowedRoot)) {
    $allowPathsOk = $false
    $allowDetail = "allow_path_outside_root:$candidate"
    break
  }
  if (Test-PathUnderOrEqual -Path $candidate -BasePath $secretsPath) {
    $allowPathsOk = $false
    $allowDetail = "allow_path_points_to_secrets"
    break
  }
}
$checks.Add([pscustomobject]@{ name = "allow_paths"; ok = $allowPathsOk; detail = $allowDetail }) | Out-Null

$requiredAllowOk = $true
$requiredAllowDetail = "required_allowlist_ok"
if ($requiredAllow.Count -gt 0) {
  foreach ($must in $requiredAllow) {
    $mustPath = Resolve-FullPath -Path (Join-Path $allowedRoot $must)
    $matched = $false
    foreach ($ap in $AllowPaths) {
      if ([string]::IsNullOrWhiteSpace($ap)) { continue }
      $apFull = Resolve-FullPath -Path $ap
      if (Test-PathUnderOrEqual -Path $apFull -BasePath $mustPath) {
        $matched = $true
        break
      }
    }
    if (-not $matched) {
      $requiredAllowOk = $false
      $requiredAllowDetail = "missing_required_allow_prefix:$must"
      break
    }
  }
}
$checks.Add([pscustomobject]@{ name = "required_allowlist"; ok = $requiredAllowOk; detail = $requiredAllowDetail }) | Out-Null

$networkOk = $true
$networkDetail = "network_off_default"
if ($needsNetwork) {
  $expected = "NETWORK_OK:$TaskId"
  $networkOk = ($NetworkToken -eq $expected)
  $networkDetail = if ($networkOk) { "network_token_valid" } else { "network_token_invalid_expected=$expected" }
}
$checks.Add([pscustomobject]@{ name = "network"; ok = $networkOk; detail = $networkDetail }) | Out-Null

$destructiveOk = $true
$destructiveDetail = "destructive_not_required"
if ($needsDestructive) {
  $destructiveOk = ($ApprovalToken -eq "APPROVE_DESTRUCTIVE_STEP")
  $destructiveDetail = if ($destructiveOk) { "destructive_token_valid" } else { "missing_or_invalid_destructive_token" }
}
$checks.Add([pscustomobject]@{ name = "destructive"; ok = $destructiveOk; detail = $destructiveDetail }) | Out-Null

$policyOk = $true
$policyDetail = "policy_defaults_used"
if ($policy -ne $null) {
  try {
    $policyRoot = [string]$policy.root.allowed_root
    if ($policyRoot -and (Resolve-FullPath -Path $policyRoot) -ne $allowedRoot) {
      $policyOk = $false
      $policyDetail = "policy_root_mismatch"
    } else {
      $policyDetail = "policy_json_loaded"
    }
  } catch {
    $policyDetail = "policy_json_partial"
  }
}
$checks.Add([pscustomobject]@{ name = "policy"; ok = $policyOk; detail = $policyDetail }) | Out-Null

$ok = ($checks | Where-Object { -not $_.ok }).Count -eq 0
$result = [ordered]@{
  ok = $ok
  action = $Action
  task_id = $TaskId
  root = $rootFull
  needs_network = $needsNetwork
  needs_destructive = $needsDestructive
  checks = $checks
  generated_at = (Get-Date -Format o)
}

# Menschliche Zusammenfassung (DE)
if ($ok) {
  Write-Output "[GATE] OK: Aktion '$Action' ist freigegeben."
} else {
  Write-Output "[GATE] BLOCKIERT: Aktion '$Action' wurde gestoppt."
  foreach ($c in $checks) {
    if (-not $c.ok) {
      Write-Output ("[GATE] Grund: " + $c.name + " -> " + $c.detail)
    }
  }
}

$result | ConvertTo-Json -Depth 10
if ($ok) { exit 0 }
exit 2
