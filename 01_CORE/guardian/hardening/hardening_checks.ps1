param()

$ErrorActionPreference = "Stop"

# English comment: fixed sandbox root for local hardening scope.
$SandboxRoot = "C:\Users\volke\Vo3lk3r"

function Get-PolicyRank {
  param([string]$Policy)
  $map = @{
    "Restricted"   = 6
    "AllSigned"    = 5
    "RemoteSigned" = 4
    "Unrestricted" = 3
    "Bypass"       = 2
    "Undefined"    = 1
    "Default"      = 1
  }
  if ($map.ContainsKey($Policy)) { return $map[$Policy] }
  return 0
}

function Is-AdminContext {
  # English comment: detect elevated shell using Windows principal role check.
  $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
  $principal = New-Object Security.Principal.WindowsPrincipal($identity)
  return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

$currentUserPolicy = (Get-ExecutionPolicy -Scope CurrentUser).ToString()
$localMachinePolicy = (Get-ExecutionPolicy -Scope LocalMachine).ToString()
$isAdmin = Is-AdminContext

$recommended = "RemoteSigned"
$recommendedRank = Get-PolicyRank $recommended
$cuRank = Get-PolicyRank $currentUserPolicy
$lmRank = Get-PolicyRank $localMachinePolicy

# English comment: if any active scope is at least as strict as RemoteSigned, treat as compliant.
$compliant = ($cuRank -ge $recommendedRank) -or ($lmRank -ge $recommendedRank)

Write-Output "VO3LK3R HARDENING CHECK"
Write-Output ("Sandbox Root: " + $SandboxRoot)
Write-Output ("ExecutionPolicy CurrentUser: " + $currentUserPolicy)
Write-Output ("ExecutionPolicy LocalMachine: " + $localMachinePolicy)
Write-Output ("Running as Admin: " + $isAdmin)

if ($compliant) {
  Write-Output "RESULT: PASS"
  Write-Output "Hint: Policy is already RemoteSigned or stricter."
  exit 0
}

Write-Output "RESULT: FAIL"
Write-Output "Next command hints (manual, no auto-change):"
Write-Output "  Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned"
Write-Output "  Get-ExecutionPolicy -List"
exit 1
