param(
  [Parameter(Mandatory = $true)][string]$Command,
  [string[]]$Args = @(),
  [string]$Cwd = "C:\Users\volke\Vo3lk3r",
  [Parameter(Mandatory = $true)][string]$TaskId,
  [switch]$DryRun,
  [string]$NetworkToken = "",
  [string]$ApprovalToken = ""
)

$ErrorActionPreference = "Stop"

$Root = "C:\Users\volke\Vo3lk3r"
$PolicyPath = Join-Path $Root "01_CORE\sandbox\sandbox_policy.json"
$GuardPath = Join-Path $Root "01_CORE\sandbox\sandbox_guard.ps1"
$SandboxLog = Join-Path $Root "01_CORE\monitoring\logs\sandbox.log"

if (-not (Test-Path $GuardPath)) { throw "sandbox guard missing: $GuardPath" }
. $GuardPath

$policy = Get-SandboxPolicy -PolicyPath $PolicyPath

if ([string]::IsNullOrWhiteSpace($NetworkToken) -and $env:VO3LKR_NETWORK_TOKEN) {
  $NetworkToken = $env:VO3LKR_NETWORK_TOKEN
}
if ([string]::IsNullOrWhiteSpace($ApprovalToken) -and $env:VO3LKR_APPROVAL_TOKEN) {
  $ApprovalToken = $env:VO3LKR_APPROVAL_TOKEN
}

$validation = Validate-SandboxRequest `
  -Policy $policy `
  -TaskId $TaskId `
  -Command $Command `
  -Args $Args `
  -Cwd $Cwd `
  -NetworkToken $NetworkToken `
  -ApprovalToken $ApprovalToken

$decision = if ($validation.allow) { "allow" } else { "deny" }
$exitCode = -1
$stdout = ""
$stderr = ""

if ($validation.allow) {
  if ($DryRun) {
    $exitCode = 0
    $stdout = "dry_run_allowed"
  } else {
    $exe = $Command
    $finalArgs = @($Args)
    if ($Command -like "*.ps1") {
      $exe = "pwsh"
      $finalArgs = @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File", $Command) + $Args
    }

    try {
      $psi = New-Object System.Diagnostics.ProcessStartInfo
      $psi.FileName = $exe
      foreach ($arg in $finalArgs) { [void]$psi.ArgumentList.Add([string]$arg) }
      $psi.WorkingDirectory = [string]$validation.resolved_cwd
      $psi.RedirectStandardOutput = $true
      $psi.RedirectStandardError = $true
      $psi.UseShellExecute = $false
      $psi.CreateNoWindow = $true

      $proc = [System.Diagnostics.Process]::Start($psi)
      $stdout = $proc.StandardOutput.ReadToEnd()
      $stderr = $proc.StandardError.ReadToEnd()
      $proc.WaitForExit()
      $exitCode = [int]$proc.ExitCode
    } catch {
      $stderr = $_.Exception.Message
      $exitCode = 127
    }
  }
} else {
  $stderr = "sandbox_denied:$($validation.reason)"
  $exitCode = 126
}

$entry = @{
  timestamp = (Get-Date -Format o)
  task_id = $TaskId
  cwd = $validation.resolved_cwd
  cmd = $Command
  args = $Args
  decision = $decision
  reason = $validation.reason
  network_required = [bool]$validation.network_required
  destructive_required = [bool]$validation.destructive_required
  referenced_paths = @($validation.referenced_paths)
  exit_code = $exitCode
}
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $SandboxLog) | Out-Null
Add-Content -Path $SandboxLog -Value ($entry | ConvertTo-Json -Depth 20 -Compress)

$result = @{
  ok = $validation.allow -and ($exitCode -eq 0)
  decision = $decision
  reason = $validation.reason
  task_id = $TaskId
  cwd = $validation.resolved_cwd
  cmd = $Command
  args = $Args
  exit_code = $exitCode
  stdout = $stdout
  stderr = $stderr
}
$result | ConvertTo-Json -Depth 20

if ($validation.allow -and $exitCode -eq 0) { exit 0 } else { exit 1 }
