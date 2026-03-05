param(
  [string]$Root = "C:\Users\volke\Vo3lk3r",
  [string]$TaskId = "",
  [switch]$NeedsNetwork,
  [string]$NetworkToken = "",
  [switch]$NeedsDestructive,
  [string[]]$DestructiveAllowlist = @(),
  [string]$DestructiveToken = ""
)

$ErrorActionPreference = "Stop"

function Resolve-FullPath {
  param([Parameter(Mandatory = $true)][string]$Path)
  return [System.IO.Path]::GetFullPath($Path).TrimEnd('\')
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

$allowedRoot = Resolve-FullPath -Path "C:\Users\volke\Vo3lk3r"
$rootPath = Resolve-FullPath -Path $Root
$contextFile = Join-Path $allowedRoot "01_SYSTEM\CONTEXT.md"
$policyFile = Join-Path $allowedRoot "01_SYSTEM\POLICY.md"
$logRoot = Join-Path $allowedRoot "04_OUTPUT\logs"
$now = Get-Date
$runId = $now.ToString("yyyyMMdd_HHmmss")
if ([string]::IsNullOrWhiteSpace($TaskId)) {
  $TaskId = "task_$runId"
}

New-Item -ItemType Directory -Force -Path $logRoot | Out-Null
$logFile = Join-Path $logRoot "preflight_$runId.json"

$checks = New-Object System.Collections.Generic.List[object]

$rootExists = Test-Path -LiteralPath $rootPath
$rootAllowed = ($rootPath -eq $allowedRoot) -and $rootExists
$checks.Add([pscustomobject]@{
  name = "root_guard"
  ok = $rootAllowed
  detail = if ($rootAllowed) { "root_ok" } else { "root_mismatch_or_missing: $rootPath" }
}) | Out-Null

$ssotOk = (Test-Path -LiteralPath $contextFile) -and (Test-Path -LiteralPath $policyFile)
$checks.Add([pscustomobject]@{
  name = "ssot_presence"
  ok = $ssotOk
  detail = if ($ssotOk) { "context_policy_present" } else { "missing_context_or_policy" }
}) | Out-Null

$secretsPath = Join-Path $allowedRoot "01_SYSTEM\SECRETS"
$checks.Add([pscustomobject]@{
  name = "secrets_guard"
  ok = $true
  detail = "forbidden_path=$secretsPath\*"
}) | Out-Null

$networkOk = $true
$networkDetail = "network_off_default"
if ($NeedsNetwork) {
  $expectedNetworkToken = "NETWORK_OK:$TaskId"
  $networkOk = ($NetworkToken -eq $expectedNetworkToken)
  $networkDetail = if ($networkOk) { "network_token_valid" } else { "network_token_missing_or_invalid_expected=$expectedNetworkToken" }
}
$checks.Add([pscustomobject]@{
  name = "network_gate"
  ok = $networkOk
  detail = $networkDetail
}) | Out-Null

$destructiveOk = $true
$destructiveDetail = "destructive_block_default"
if ($NeedsDestructive) {
  $expectedDestructiveToken = "APPROVE_DESTRUCTIVE:$TaskId"
  $allowlistOk = $DestructiveAllowlist.Count -gt 0
  $allPathsInsideRoot = $true
  foreach ($rawPath in $DestructiveAllowlist) {
    if ([string]::IsNullOrWhiteSpace($rawPath)) {
      $allPathsInsideRoot = $false
      break
    }
    $candidate = Resolve-FullPath -Path $rawPath
    if (-not (Test-PathUnderOrEqual -Path $candidate -BasePath $allowedRoot)) {
      $allPathsInsideRoot = $false
      break
    }
  }
  $tokenOk = ($DestructiveToken -eq $expectedDestructiveToken)
  $destructiveOk = $tokenOk -and $allowlistOk -and $allPathsInsideRoot
  $destructiveDetail = if ($destructiveOk) {
    "destructive_token_and_allowlist_valid"
  } else {
    "destructive_gate_failed_expected_token=$expectedDestructiveToken allowlist_ok=$allowlistOk paths_inside_root=$allPathsInsideRoot"
  }
}
$checks.Add([pscustomobject]@{
  name = "destructive_gate"
  ok = $destructiveOk
  detail = $destructiveDetail
}) | Out-Null

$ok = ($checks | Where-Object { -not $_.ok }).Count -eq 0
$result = [pscustomobject]@{
  run_id = $runId
  task_id = $TaskId
  root = $rootPath
  allowed_root = $allowedRoot
  needs_network = [bool]$NeedsNetwork
  needs_destructive = [bool]$NeedsDestructive
  ok = $ok
  checks = $checks
  generated_at = $now.ToString("o")
}

$result | ConvertTo-Json -Depth 8 | Set-Content -Path $logFile -Encoding UTF8
$result | ConvertTo-Json -Depth 8

if ($ok) {
  exit 0
}
exit 2
