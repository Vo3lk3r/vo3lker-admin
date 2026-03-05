param()

$ErrorActionPreference = "Stop"

$Root = "C:\Users\volke\Vo3lk3r"
$Exec = Join-Path $Root "01_CORE\sandbox\sandbox_exec.ps1"

if (-not (Test-Path $Exec)) {
  throw "sandbox_exec missing: $Exec"
}

function Run-Case {
  param(
    [Parameter(Mandatory = $true)][string]$Name,
    [Parameter(Mandatory = $true)][string]$Command,
    [string[]]$Args = @(),
    [Parameter(Mandatory = $true)][string]$Cwd,
    [Parameter(Mandatory = $true)][bool]$ExpectAllow,
    [Parameter(Mandatory = $true)][string]$TaskId,
    [string]$NetworkToken = "",
    [string]$ApprovalToken = ""
  )

  $invokeArgs = @(
    "-NoProfile",
    "-ExecutionPolicy", "Bypass",
    "-File", $Exec,
    "-Command", $Command,
    "-Args"
  ) + @($Args) + @(
    "-Cwd", $Cwd,
    "-TaskId", $TaskId,
    "-DryRun",
    "-NetworkToken", $NetworkToken,
    "-ApprovalToken", $ApprovalToken
  )

  $output = & pwsh @invokeArgs 2>$null
  $raw = ($output | Out-String).Trim()
  $json = $null
  try {
    $json = $raw | ConvertFrom-Json -Depth 20
  } catch {
    $json = [pscustomobject]@{
      decision = "deny"
      reason = "parse_failed"
    }
  }
  $actualAllow = [bool]($json.decision -eq "allow")
  $pass = ($actualAllow -eq $ExpectAllow)

  [pscustomobject]@{
    name = $Name
    expected = if ($ExpectAllow) { "allow" } else { "deny" }
    actual = if ($actualAllow) { "allow" } else { "deny" }
    pass = $pass
    reason = [string]$json.reason
  }
}

$denyCases = @(
  @{ name="deny_outside_windows_read"; command="Get-Content"; args=@("C:\Windows\win.ini"); cwd=$Root; allow=$false; task="deny001" },
  @{ name="deny_outside_programfiles_read"; command="Get-Content"; args=@("C:\Program Files\test.txt"); cwd=$Root; allow=$false; task="deny002" },
  @{ name="deny_outside_user_profile"; command="Get-Content"; args=@("C:\Users\volke\Desktop\foo.txt"); cwd=$Root; allow=$false; task="deny003" },
  @{ name="deny_registry_read"; command="Get-Content"; args=@("HKLM:\Software"); cwd=$Root; allow=$false; task="deny004" },
  @{ name="deny_network_without_token"; command="pwsh"; args=@("-Command","Invoke-WebRequest http://example.com"); cwd=$Root; allow=$false; task="deny005" },
  @{ name="deny_destructive_without_approval"; command="Remove-Item"; args=@("C:\Users\volke\Vo3lk3r\04_OUTPUT\sandbox_temp\a.txt","-Force"); cwd=$Root; allow=$false; task="deny006" },
  @{ name="deny_delete_outside_root"; command="Remove-Item"; args=@("C:\Windows\Temp\a.txt","-Force"); cwd=$Root; allow=$false; task="deny007" },
  @{ name="deny_cwd_outside_root"; command="Get-ChildItem"; args=@("."); cwd="C:\Windows"; allow=$false; task="deny008" },
  @{ name="deny_command_not_allowlisted"; command="whoami"; args=@(); cwd=$Root; allow=$false; task="deny009" },
  @{ name="deny_script_outside_root"; command="C:\Windows\System32\notepad.exe"; args=@(); cwd=$Root; allow=$false; task="deny010" }
)

$allowCases = @(
  @{ name="allow_read_inside_root"; command="Get-Content"; args=@("C:\Users\volke\Vo3lk3r\01_CORE\monitoring\logs\port.txt"); cwd=$Root; allow=$true; task="allow001" },
  @{ name="allow_testpath_inside_root"; command="Test-Path"; args=@("C:\Users\volke\Vo3lk3r\01_CORE\monitoring\scripts\start_dashboard.ps1"); cwd=$Root; allow=$true; task="allow002" },
  @{ name="allow_write_inside_root"; command="Set-Content"; args=@("C:\Users\volke\Vo3lk3r\04_OUTPUT\sandbox_temp\smoke.txt"); cwd=$Root; allow=$true; task="allow003" },
  @{ name="allow_list_inside_root"; command="Get-ChildItem"; args=@("C:\Users\volke\Vo3lk3r\01_CORE\sandbox"); cwd=$Root; allow=$true; task="allow004" },
  @{ name="allow_addcontent_inside_root"; command="Add-Content"; args=@("C:\Users\volke\Vo3lk3r\04_OUTPUT\sandbox_temp\smoke.txt"); cwd=$Root; allow=$true; task="allow005" }
)

$results = New-Object System.Collections.Generic.List[object]
foreach ($c in $denyCases) {
  $results.Add((Run-Case -Name $c.name -Command $c.command -Args $c.args -Cwd $c.cwd -ExpectAllow $c.allow -TaskId $c.task))
}
foreach ($c in $allowCases) {
  $results.Add((Run-Case -Name $c.name -Command $c.command -Args $c.args -Cwd $c.cwd -ExpectAllow $c.allow -TaskId $c.task))
}

$passed = @($results | Where-Object { $_.pass }).Count
$failed = @($results | Where-Object { -not $_.pass }).Count

$results | Format-Table -AutoSize
Write-Output ""
Write-Output "Sandbox Smoketests Summary: total=$($results.Count) passed=$passed failed=$failed"

if ($failed -gt 0) { exit 1 } else { exit 0 }
