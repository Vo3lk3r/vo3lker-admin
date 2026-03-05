$ErrorActionPreference = "Stop"

function Get-SandboxPolicy {
  param(
    [Parameter(Mandatory = $true)][string]$PolicyPath
  )

  if (-not (Test-Path $PolicyPath)) {
    throw "sandbox policy missing: $PolicyPath"
  }
  $raw = Get-Content -Path $PolicyPath -Raw -Encoding UTF8
  $policy = $raw | ConvertFrom-Json -Depth 100
  if (-not $policy.root) {
    throw "sandbox policy invalid: root missing"
  }
  return $policy
}

function Resolve-FullPathSafe {
  param(
    [Parameter(Mandatory = $true)][string]$Path,
    [Parameter(Mandatory = $true)][string]$BasePath
  )

  $candidate = $Path.Trim('"').Trim("'")
  if ([string]::IsNullOrWhiteSpace($candidate)) {
    return ""
  }
  if ([System.IO.Path]::IsPathRooted($candidate)) {
    return [System.IO.Path]::GetFullPath($candidate)
  }
  return [System.IO.Path]::GetFullPath((Join-Path $BasePath $candidate))
}

function Test-IsUnderRoot {
  param(
    [Parameter(Mandatory = $true)][string]$Path,
    [Parameter(Mandatory = $true)][string]$Root
  )
  $normRoot = [System.IO.Path]::GetFullPath($Root).TrimEnd('\')
  $normPath = [System.IO.Path]::GetFullPath($Path)
  return $normPath.StartsWith("$normRoot\", [System.StringComparison]::OrdinalIgnoreCase) -or ($normPath -ieq $normRoot)
}

function Get-ReferencedPaths {
  param(
    [Parameter(Mandatory = $true)][string]$Command,
    [Parameter(Mandatory = $true)][string[]]$Args,
    [Parameter(Mandatory = $true)][string]$Cwd
  )

  $tokens = @($Command) + $Args
  $results = New-Object System.Collections.Generic.List[string]

  foreach ($token in $tokens) {
    if ([string]::IsNullOrWhiteSpace($token)) { continue }
    $clean = $token.Trim('"').Trim("'")

    if ($clean -match '^(HKLM:|HKCU:|HKEY_)') {
      $results.Add($clean)
      continue
    }

    if ($clean -match '^[A-Za-z]:\\') {
      $results.Add($clean)
      continue
    }

    if ($clean -match '^[./\\]') {
      try {
        $results.Add((Resolve-FullPathSafe -Path $clean -BasePath $Cwd))
      } catch { }
      continue
    }

    if ($clean -match '(\\|/)' -and $clean -match '\.(ps1|py|json|txt|md|yaml|yml|log|csv|cmd|bat)$') {
      try {
        $results.Add((Resolve-FullPathSafe -Path $clean -BasePath $Cwd))
      } catch { }
      continue
    }
  }
  return @($results | Select-Object -Unique)
}

function Test-NetworkRequired {
  param(
    [Parameter(Mandatory = $true)][string]$Command,
    [Parameter(Mandatory = $true)][string[]]$Args
  )
  $joined = (@($Command) + $Args) -join " "
  return ($joined -match '(?i)(https?://|Invoke-WebRequest|curl\b|wget\b|Start-BitsTransfer|Test-NetConnection|Resolve-DnsName)')
}

function Test-DestructiveRequired {
  param(
    [Parameter(Mandatory = $true)][string]$Command,
    [Parameter(Mandatory = $true)][string[]]$Args,
    [Parameter(Mandatory = $true)][object]$Policy
  )
  $joined = (@($Command) + $Args) -join " "
  return ($joined -match [string]$Policy.destructive.command_regex)
}

function Test-CommandAllowlisted {
  param(
    [Parameter(Mandatory = $true)][string]$Command,
    [Parameter(Mandatory = $true)][object]$Policy
  )
  foreach ($pattern in $Policy.allowed_command_regex) {
    if ($Command -match [string]$pattern) { return $true }
  }
  return $false
}

function Test-PathBlocked {
  param(
    [Parameter(Mandatory = $true)][string]$Path,
    [Parameter(Mandatory = $true)][string]$Root,
    [Parameter(Mandatory = $true)][object]$Policy
  )
  if ($Path -match '^(HKLM:|HKCU:|HKEY_)') { return $true }
  if (Test-IsUnderRoot -Path $Path -Root $Root) { return $false }

  foreach ($prefix in $Policy.blocked_path_prefixes) {
    $p = [string]$prefix
    if ($Path.StartsWith($p, [System.StringComparison]::OrdinalIgnoreCase)) {
      return $true
    }
  }
  return $true
}

function Test-DestructiveAllowlisted {
  param(
    [Parameter(Mandatory = $true)][string]$Command,
    [Parameter(Mandatory = $true)][string[]]$Paths,
    [Parameter(Mandatory = $true)][object]$Policy
  )
  foreach ($rule in $Policy.destructive.allowlist) {
    $cmdOk = $Command -match [string]$rule.command_regex
    if (-not $cmdOk) { continue }
    foreach ($p in $Paths) {
      if ([string]$p -match [string]$rule.path_regex) {
        return $true
      }
    }
  }
  return $false
}

function Validate-SandboxRequest {
  param(
    [Parameter(Mandatory = $true)][object]$Policy,
    [Parameter(Mandatory = $true)][string]$TaskId,
    [Parameter(Mandatory = $true)][string]$Command,
    [Parameter(Mandatory = $true)][string[]]$Args,
    [Parameter(Mandatory = $true)][string]$Cwd,
    [string]$NetworkToken = "",
    [string]$ApprovalToken = ""
  )

  $root = [System.IO.Path]::GetFullPath([string]$Policy.root)
  $resolvedCwd = Resolve-FullPathSafe -Path $Cwd -BasePath $root
  if (-not (Test-IsUnderRoot -Path $resolvedCwd -Root $root)) {
    return @{
      allow = $false
      reason = "cwd_outside_root"
      root = $root
      resolved_cwd = $resolvedCwd
      referenced_paths = @()
      network_required = $false
      destructive_required = $false
    }
  }

  if (-not (Test-CommandAllowlisted -Command $Command -Policy $Policy)) {
    return @{
      allow = $false
      reason = "command_not_allowlisted_default_deny"
      root = $root
      resolved_cwd = $resolvedCwd
      referenced_paths = @()
      network_required = $false
      destructive_required = $false
    }
  }

  $refPaths = Get-ReferencedPaths -Command $Command -Args $Args -Cwd $resolvedCwd
  foreach ($p in $refPaths) {
    if (Test-PathBlocked -Path $p -Root $root -Policy $Policy) {
      return @{
        allow = $false
        reason = "referenced_path_blocked_or_outside_root"
        root = $root
        resolved_cwd = $resolvedCwd
        referenced_paths = $refPaths
        network_required = $false
        destructive_required = $false
      }
    }
  }

  $needsNetwork = Test-NetworkRequired -Command $Command -Args $Args
  if ($needsNetwork -and [bool]$Policy.network.default_off) {
    $expected = "$($Policy.network.token_prefix)$TaskId"
    if ($NetworkToken -ne $expected) {
      return @{
        allow = $false
        reason = "network_blocked_missing_token"
        root = $root
        resolved_cwd = $resolvedCwd
        referenced_paths = $refPaths
        network_required = $true
        destructive_required = $false
      }
    }
  }

  $needsDestructive = Test-DestructiveRequired -Command $Command -Args $Args -Policy $Policy
  if ($needsDestructive -and [bool]$Policy.destructive.default_off) {
    if ($ApprovalToken -ne [string]$Policy.destructive.approval_token) {
      return @{
        allow = $false
        reason = "destructive_blocked_missing_approval"
        root = $root
        resolved_cwd = $resolvedCwd
        referenced_paths = $refPaths
        network_required = $needsNetwork
        destructive_required = $true
      }
    }
    if (-not (Test-DestructiveAllowlisted -Command $Command -Paths $refPaths -Policy $Policy)) {
      return @{
        allow = $false
        reason = "destructive_blocked_not_allowlisted"
        root = $root
        resolved_cwd = $resolvedCwd
        referenced_paths = $refPaths
        network_required = $needsNetwork
        destructive_required = $true
      }
    }
  }

  return @{
    allow = $true
    reason = "allowed"
    root = $root
    resolved_cwd = $resolvedCwd
    referenced_paths = $refPaths
    network_required = $needsNetwork
    destructive_required = $needsDestructive
  }
}
