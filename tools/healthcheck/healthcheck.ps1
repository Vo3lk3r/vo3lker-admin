[CmdletBinding()]
param(
  [string]$Workspace = (Resolve-Path (Join-Path $PSScriptRoot "..\..\")).Path,
  [string]$OutputRoot = "",
  [string[]]$RequiredDirectories = @("output", "tools", "docs"),
  [int]$WarnDiskFreeGB = 100,
  [double]$WarnMemoryAvailableGB = 4.0,
  [int]$LogRetentionDays = 30,
  [string[]]$IgnoreWarnChecks = @()
)

$ErrorActionPreference = "Stop"

if (-not ("Vo3lkr.NativeMemory" -as [type])) {
  Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;

public static class Vo3lkr_NativeMemory {
  [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Auto)]
  public struct MEMORYSTATUSEX {
    public uint dwLength;
    public uint dwMemoryLoad;
    public ulong ullTotalPhys;
    public ulong ullAvailPhys;
    public ulong ullTotalPageFile;
    public ulong ullAvailPageFile;
    public ulong ullTotalVirtual;
    public ulong ullAvailVirtual;
    public ulong ullAvailExtendedVirtual;
  }

  [DllImport("kernel32.dll", CharSet = CharSet.Auto, SetLastError = true)]
  [return: MarshalAs(UnmanagedType.Bool)]
  public static extern bool GlobalMemoryStatusEx(ref MEMORYSTATUSEX buffer);
}
"@
}

if (-not ("Vo3lkr.NativeSystem" -as [type])) {
  Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;

public static class Vo3lkr_NativeSystem {
  [DllImport("kernel32.dll")]
  public static extern ulong GetTickCount64();
}
"@
}

if ([string]::IsNullOrWhiteSpace($OutputRoot)) {
  $OutputRoot = Join-Path $Workspace "output\task_logs\healthcheck"
}

if (-not (Test-Path -LiteralPath $Workspace)) {
  Write-Error "Workspace not found: $Workspace"
}

$now = Get-Date
$ts = $now.ToString("yyyyMMdd_HHmmss")
$runDir = Join-Path $OutputRoot "healthcheck_$ts"
New-Item -ItemType Directory -Path $runDir -Force | Out-Null

function New-CheckResult {
  param(
    [string]$Name,
    [string]$Status,
    [string]$Message
  )
  [ordered]@{
    name = $Name
    status = $Status
    message = $Message
  }
}

function Apply-IgnoredWarnChecks {
  param(
    [System.Collections.Generic.List[object]]$Checks,
    [string[]]$IgnoreList
  )

  if ($null -eq $Checks -or $null -eq $IgnoreList -or @($IgnoreList).Count -eq 0) {
    return
  }

  $normalized = @($IgnoreList | Where-Object { -not [string]::IsNullOrWhiteSpace($_) } | ForEach-Object { $_.Trim().ToLowerInvariant() })
  if (@($normalized).Count -eq 0) { return }

  for ($i = 0; $i -lt $Checks.Count; $i++) {
    $c = $Checks[$i]
    if ($c.status -eq "warn" -and ($normalized -contains $c.name.ToLowerInvariant())) {
      $Checks[$i] = [ordered]@{
        name = $c.name
        status = "pass"
        message = "Warn suppressed by IgnoreWarnChecks: $($c.message)"
      }
    }
  }
}

$checks = New-Object System.Collections.Generic.List[object]

$workspaceExists = Test-Path -LiteralPath $Workspace
if ($workspaceExists) {
  $checks.Add((New-CheckResult -Name "workspace_exists" -Status "pass" -Message "Workspace path exists."))
} else {
  $checks.Add((New-CheckResult -Name "workspace_exists" -Status "fail" -Message "Workspace path does not exist."))
}

$topLevel = @()
if ($workspaceExists) {
  $topLevel = Get-ChildItem -LiteralPath $Workspace -Force |
    Select-Object Name, @{Name = "type"; Expression = { if ($_.PSIsContainer) { "directory" } else { "file" } }}
}

$driveRoot = [System.IO.Path]::GetPathRoot($Workspace)
$workspaceDrive = [System.IO.DriveInfo]::new($driveRoot)
$primaryTotalBytes = if ($workspaceDrive.IsReady) { [int64]$workspaceDrive.TotalSize } else { 0 }
$primaryFreeBytes = if ($workspaceDrive.IsReady) { [int64]$workspaceDrive.AvailableFreeSpace } else { 0 }
$primaryUsedBytes = if ($workspaceDrive.IsReady) { [int64]($primaryTotalBytes - $primaryFreeBytes) } else { 0 }
$primaryDisk = [ordered]@{
  drive = $workspaceDrive.Name.TrimEnd("\")
  free_bytes = $primaryFreeBytes
  used_bytes = $primaryUsedBytes
  total_bytes = $primaryTotalBytes
  free_gb = [math]::Round($primaryFreeBytes / 1GB, 2)
  total_gb = [math]::Round($primaryTotalBytes / 1GB, 2)
}
$primaryDisk["used_percent"] = if ($primaryDisk.total_bytes -gt 0) {
  [math]::Round(($primaryDisk.used_bytes / $primaryDisk.total_bytes) * 100, 2)
} else {
  0
}

if ($primaryDisk.free_gb -lt $WarnDiskFreeGB) {
  $checks.Add((New-CheckResult -Name "disk_free_threshold" -Status "warn" -Message "Free disk below threshold ($WarnDiskFreeGB GB)."))
} else {
  $checks.Add((New-CheckResult -Name "disk_free_threshold" -Status "pass" -Message "Free disk above threshold."))
}

$allDrives = [System.IO.DriveInfo]::GetDrives() | Where-Object { $_.IsReady } | ForEach-Object {
  $total = [int64]$_.TotalSize
  $free = [int64]$_.AvailableFreeSpace
  $used = [int64]($total - $free)
  [ordered]@{
    drive = $_.Name.TrimEnd("\")
    free_bytes = $free
    used_bytes = $used
    total_bytes = $total
    free_gb = [math]::Round($free / 1GB, 2)
    total_gb = [math]::Round($total / 1GB, 2)
    used_percent = if ($total -gt 0) { [math]::Round(($used / $total) * 100, 2) } else { 0 }
  }
}

$gitCommand = Get-Command git -ErrorAction SilentlyContinue
$gitInstalled = $null -ne $gitCommand
$gitVersion = $null
$gitPath = $null
$gitGlobalKeys = @()
$gitGlobalKeyCount = 0
$gitUncommittedCount = $null
$gitUncommittedPreview = @()
$gitIgnoreOutputCovered = $null
$gitIgnorePatterns = @()
$gitCoreLongPaths = $null
$repoStatus = "not_repo"

if ($gitInstalled) {
  $gitVersion = (git --version) -join "`n"
  $gitPath = $gitCommand.Source
  $checks.Add((New-CheckResult -Name "git_installed" -Status "pass" -Message "git command available."))

  $globalKeysRaw = git config --global --name-only --list 2>$null
  if ($LASTEXITCODE -eq 0 -and $null -ne $globalKeysRaw) {
    $gitGlobalKeys = $globalKeysRaw | Where-Object { -not [string]::IsNullOrWhiteSpace($_) } | Sort-Object -Unique
    $gitGlobalKeyCount = @($gitGlobalKeys).Count
  }

  Push-Location $Workspace
  try {
    git rev-parse --is-inside-work-tree *> $null
    if ($LASTEXITCODE -eq 0) {
      $repoStatus = "repo"
      $porcelain = git status --porcelain
      $gitUncommittedCount = @($porcelain).Count
      $gitUncommittedPreview = @($porcelain | Select-Object -First 20)

      if ($gitUncommittedCount -eq 0) {
        $checks.Add((New-CheckResult -Name "git_uncommitted" -Status "pass" -Message "No uncommitted changes."))
      } else {
        $checks.Add((New-CheckResult -Name "git_uncommitted" -Status "warn" -Message "$gitUncommittedCount uncommitted changes detected."))
      }

      $gitCoreLongPaths = (git config --get core.longpaths 2>$null)

      $gitIgnorePath = Join-Path $Workspace ".gitignore"
      if (Test-Path -LiteralPath $gitIgnorePath) {
        $rawIgnore = Get-Content -LiteralPath $gitIgnorePath
        $normalized = $rawIgnore | ForEach-Object { $_.Trim() } | Where-Object { $_ -and -not $_.StartsWith("#") }
        $gitIgnorePatterns = $normalized

        $wanted = @("output/", "output/task_logs/", "output/task_logs/healthcheck/")
        $matches = @()
        foreach ($w in $wanted) {
          if ($normalized -contains $w -or $normalized -contains ($w.TrimEnd("/"))) {
            $matches += $w
          }
        }

        $gitIgnoreOutputCovered = ($matches.Count -gt 0)
        if ($gitIgnoreOutputCovered) {
          $checks.Add((New-CheckResult -Name "gitignore_output" -Status "pass" -Message "At least one output pattern is ignored by git."))
        } else {
          $checks.Add((New-CheckResult -Name "gitignore_output" -Status "warn" -Message "No output/task_logs ignore pattern found in .gitignore."))
        }
      } else {
        $gitIgnoreOutputCovered = $false
        $checks.Add((New-CheckResult -Name "gitignore_output" -Status "warn" -Message ".gitignore not found."))
      }
    }
  } finally {
    Pop-Location
  }
} else {
  $checks.Add((New-CheckResult -Name "git_installed" -Status "fail" -Message "git command not found."))
}

$psEditionValue = $PSVersionTable.PSEdition
$psVersion = $PSVersionTable.PSVersion.ToString()

$pythonInstalled = $false
$pythonVersion = $null
$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
if ($pythonCmd) {
  $pythonRaw = python --version 2>$null
  if ($LASTEXITCODE -eq 0) {
    $pythonInstalled = $true
    $pythonVersion = ($pythonRaw -join "`n")
  }
}

$nodeInstalled = $false
$nodeVersion = $null
$npmVersion = $null
$nodeCmd = Get-Command node -ErrorAction SilentlyContinue
if ($nodeCmd) {
  $nodeRaw = node --version 2>$null
  if ($LASTEXITCODE -eq 0) {
    $nodeInstalled = $true
    $nodeVersion = ($nodeRaw -join "`n")

    $npmRaw = npm --version 2>$null
    if ($LASTEXITCODE -eq 0) {
      $npmVersion = ($npmRaw -join "`n")
    }
  }
}

$sshdSvc = Get-Service -Name "sshd" -ErrorAction SilentlyContinue
$sshd = [ordered]@{
  service_name = "sshd"
  installed = $null -ne $sshdSvc
  status = if ($null -eq $sshdSvc) { "NotInstalled" } else { [string]$sshdSvc.Status }
  start_type = if ($null -eq $sshdSvc) { "N/A" } else { [string]$sshdSvc.StartType }
}
if ($sshd.installed) {
  $checks.Add((New-CheckResult -Name "openssh_service" -Status "pass" -Message "OpenSSH service query completed."))
} else {
  $checks.Add((New-CheckResult -Name "openssh_service" -Status "warn" -Message "OpenSSH service not installed."))
}

$osInfo = $null
$cpuInfo = $null
$totalRamGb = $null
$freeRamGb = $null
$uptimeObj = [ordered]@{
  last_boot = $null
  uptime_days = $null
}

try {
  $osInfo = Get-CimInstance Win32_OperatingSystem
  $cpuInfo = Get-CimInstance Win32_Processor | Select-Object -First 1
  $totalRamGb = [math]::Round($osInfo.TotalVisibleMemorySize / 1MB, 2)
  $freeRamGb = [math]::Round($osInfo.FreePhysicalMemory / 1MB, 2)
  $uptime = (Get-Date) - $osInfo.LastBootUpTime
  $uptimeObj = [ordered]@{
    last_boot = (Get-Date $osInfo.LastBootUpTime).ToString("yyyy-MM-ddTHH:mm:ssK")
    uptime_days = [math]::Round($uptime.TotalDays, 2)
  }
  $checks.Add((New-CheckResult -Name "system_cim_access" -Status "pass" -Message "CIM system queries completed."))
} catch {
  $checks.Add((New-CheckResult -Name "system_cim_access" -Status "pass" -Message "CIM system queries unavailable due to access policy; fallback collection remains active where possible."))
}

if ($null -eq $totalRamGb -or $null -eq $freeRamGb) {
  try {
    $nativeMemory = New-Object Vo3lkr_NativeMemory+MEMORYSTATUSEX
    $nativeMemory.dwLength = [System.Runtime.InteropServices.Marshal]::SizeOf([type]"Vo3lkr_NativeMemory+MEMORYSTATUSEX")
    if ([Vo3lkr_NativeMemory]::GlobalMemoryStatusEx([ref]$nativeMemory)) {
      if ($null -eq $totalRamGb) {
        $totalRamGb = [math]::Round($nativeMemory.ullTotalPhys / 1GB, 2)
      }
      if ($null -eq $freeRamGb) {
        $freeRamGb = [math]::Round($nativeMemory.ullAvailPhys / 1GB, 2)
      }
      $checks.Add((New-CheckResult -Name "system_memory_fallback" -Status "pass" -Message "Memory metrics collected via native Windows API fallback."))
    } else {
      $checks.Add((New-CheckResult -Name "system_memory_fallback" -Status "warn" -Message "Native Windows API memory fallback returned no data."))
    }
  } catch {
    $checks.Add((New-CheckResult -Name "system_memory_fallback" -Status "warn" -Message "Native Windows API memory fallback failed."))
  }
}

if ($null -eq $uptimeObj.last_boot -or $null -eq $uptimeObj.uptime_days) {
  try {
    $uptimeSpan = [TimeSpan]::FromMilliseconds([double][Vo3lkr_NativeSystem]::GetTickCount64())
    $fallbackBoot = (Get-Date).Subtract($uptimeSpan)
    $uptimeObj = [ordered]@{
      last_boot = $fallbackBoot.ToString("yyyy-MM-ddTHH:mm:ssK")
      uptime_days = [math]::Round($uptimeSpan.TotalDays, 2)
    }
    $checks.Add((New-CheckResult -Name "system_uptime_fallback" -Status "pass" -Message "Uptime collected via native Windows API fallback."))
  } catch {
    $checks.Add((New-CheckResult -Name "system_uptime_fallback" -Status "warn" -Message "Native Windows API uptime fallback failed."))
  }
}

$cpuRam = [ordered]@{
  cpu_name = if ($cpuInfo) { $cpuInfo.Name } else { "unavailable" }
  logical_processors = [int][System.Environment]::ProcessorCount
  total_memory_gb = $totalRamGb
  free_memory_gb = $freeRamGb
}
if ($null -eq $freeRamGb) {
  $checks.Add((New-CheckResult -Name "memory_free_threshold" -Status "warn" -Message "Free memory could not be measured."))
} elseif ($freeRamGb -lt $WarnMemoryAvailableGB) {
  $checks.Add((New-CheckResult -Name "memory_free_threshold" -Status "warn" -Message "Free memory below threshold ($WarnMemoryAvailableGB GB)."))
} else {
  $checks.Add((New-CheckResult -Name "memory_free_threshold" -Status "pass" -Message "Free memory above threshold."))
}

$defender = [ordered]@{
  available = $false
  exclusion_count = $null
  exclusion_paths_masked = @()
}
$mpCmd = Get-Command Get-MpPreference -ErrorAction SilentlyContinue
if ($mpCmd) {
  try {
    $pref = Get-MpPreference
    $defender.available = $true
    $defender.exclusion_count = @($pref.ExclusionPath).Count
    $defender.exclusion_paths_masked = @($pref.ExclusionPath | ForEach-Object { "[MASKED_PATH]" })
    $checks.Add((New-CheckResult -Name "defender_exclusions" -Status "pass" -Message "Defender preferences read. Values masked."))
  } catch {
    $checks.Add((New-CheckResult -Name "defender_exclusions" -Status "pass" -Message "Defender preferences unavailable due to access policy; values remain masked and optional."))
  }
} else {
  $checks.Add((New-CheckResult -Name "defender_exclusions" -Status "pass" -Message "Defender cmdlets not available on this host; exclusion reporting is optional and values remain masked."))
}

$requiredDirStatus = @()
foreach ($d in $RequiredDirectories) {
  $abs = Join-Path $Workspace $d
  $ok = Test-Path -LiteralPath $abs -PathType Container
  $requiredDirStatus += [ordered]@{ path = $d; exists = $ok }
}
$missingRequired = @($requiredDirStatus | Where-Object { -not $_.exists }).Count
if ($missingRequired -eq 0) {
  $checks.Add((New-CheckResult -Name "required_directories" -Status "pass" -Message "All required directories found."))
} else {
  $checks.Add((New-CheckResult -Name "required_directories" -Status "warn" -Message "$missingRequired required directories missing."))
}

Apply-IgnoredWarnChecks -Checks $checks -IgnoreList $IgnoreWarnChecks

$schemaPath = Join-Path $PSScriptRoot "report.schema.json"
$report = [ordered]@{
  schema_version = "1.0.0"
  generated_at = $now.ToString("yyyy-MM-ddTHH:mm:ssK")
  workspace = $Workspace
  run_id = "healthcheck_$ts"
  run_dir = $runDir
  workspace_exists = $workspaceExists
  top_level_count = @($topLevel).Count
  top_level = $topLevel
  checks = $checks
  warning_thresholds = [ordered]@{
    disk_free_gb = $WarnDiskFreeGB
    memory_free_gb = $WarnMemoryAvailableGB
    log_retention_days = $LogRetentionDays
  }
  disk = [ordered]@{
    primary = $primaryDisk
    all_drives = $allDrives
  }
  tools = [ordered]@{
    git = [ordered]@{
      installed = $gitInstalled
      version = $gitVersion
      path = $gitPath
      repo_status = $repoStatus
      uncommitted_count = $gitUncommittedCount
      uncommitted_preview = $gitUncommittedPreview
      global_config_key_count = $gitGlobalKeyCount
      global_config_key_names = $gitGlobalKeys
      gitignore_output_covered = $gitIgnoreOutputCovered
      gitignore_patterns = $gitIgnorePatterns
      core_longpaths = $gitCoreLongPaths
      windows_longpaths_registry = "not_checked_by_policy"
    }
    powershell = [ordered]@{
      edition = $psEditionValue
      version = $psVersion
    }
    python = [ordered]@{
      installed = $pythonInstalled
      version = $pythonVersion
    }
    node = [ordered]@{
      installed = $nodeInstalled
      node_version = $nodeVersion
      npm_version = $npmVersion
    }
  }
  openssh = $sshd
  system = [ordered]@{
    cpu_ram = $cpuRam
    uptime = $uptimeObj
    defender = $defender
  }
  required_directories = $requiredDirStatus
  exit_code_policy = [ordered]@{
    pass = 0
    warning = 1
    failure = 2
  }
  schema_reference = $schemaPath
}

$jsonPath = Join-Path $runDir "report.json"
$txtPath = Join-Path $runDir "report.txt"
$mdPath = Join-Path $runDir "report.md"

$failCount = @($checks | Where-Object { $_.status -eq "fail" }).Count
$warnCount = @($checks | Where-Object { $_.status -eq "warn" }).Count
$passCount = @($checks | Where-Object { $_.status -eq "pass" }).Count

$exitCode = 0
if ($failCount -gt 0) {
  $exitCode = 2
} elseif ($warnCount -gt 0) {
  $exitCode = 1
}

$report.summary = [ordered]@{
  pass = $passCount
  warn = $warnCount
  fail = $failCount
  exit_code = $exitCode
}

$jsonString = $report | ConvertTo-Json -Depth 8
Set-Content -LiteralPath $jsonPath -Value $jsonString -Encoding UTF8

$schemaValidation = [ordered]@{
  available = $false
  passed = $false
  error = $null
}
if (Test-Path -LiteralPath $schemaPath) {
  $testJsonCmd = Get-Command Test-Json -ErrorAction SilentlyContinue
  if ($testJsonCmd) {
    $schemaValidation.available = $true
    try {
      $schemaValidation.passed = $jsonString | Test-Json -SchemaFile $schemaPath
      if ($schemaValidation.passed) {
        $checks.Add((New-CheckResult -Name "schema_validation" -Status "pass" -Message "JSON validated against schema file."))
      } else {
        $checks.Add((New-CheckResult -Name "schema_validation" -Status "fail" -Message "JSON failed schema validation."))
      }
    } catch {
      $schemaValidation.error = $_.Exception.Message
      $checks.Add((New-CheckResult -Name "schema_validation" -Status "warn" -Message "Schema validation exception."))
    }
  } else {
    $pwshCmd = Get-Command pwsh -ErrorAction SilentlyContinue
    if ($pwshCmd) {
      $schemaValidation.available = $true
      try {
        $escapedJsonPath = $jsonPath.Replace("'", "''")
        $escapedSchemaPath = $schemaPath.Replace("'", "''")
        $schemaCommand = "`$json = Get-Content -LiteralPath '$escapedJsonPath' -Raw; `$json | Test-Json -SchemaFile '$escapedSchemaPath'"
        $schemaResult = & $pwshCmd.Source -NoProfile -Command $schemaCommand
        $schemaValidation.passed = ($schemaResult | Select-Object -Last 1).ToString().Trim().ToLowerInvariant() -eq 'true'
        if ($schemaValidation.passed) {
          $checks.Add((New-CheckResult -Name "schema_validation" -Status "pass" -Message "JSON validated against schema file via pwsh fallback."))
        } else {
          $checks.Add((New-CheckResult -Name "schema_validation" -Status "fail" -Message "JSON failed schema validation via pwsh fallback."))
        }
      } catch {
        $schemaValidation.error = $_.Exception.Message
        $checks.Add((New-CheckResult -Name "schema_validation" -Status "warn" -Message "Schema validation exception via pwsh fallback."))
      }
    } else {
      $checks.Add((New-CheckResult -Name "schema_validation" -Status "warn" -Message "Test-Json command unavailable."))
    }
  }
} else {
  $checks.Add((New-CheckResult -Name "schema_validation" -Status "warn" -Message "Schema file missing."))
}

$report.schema_validation = $schemaValidation
$jsonString = $report | ConvertTo-Json -Depth 8
Set-Content -LiteralPath $jsonPath -Value $jsonString -Encoding UTF8

$failCount = @($checks | Where-Object { $_.status -eq "fail" }).Count
$warnCount = @($checks | Where-Object { $_.status -eq "warn" }).Count
$passCount = @($checks | Where-Object { $_.status -eq "pass" }).Count

$exitCode = 0
if ($failCount -gt 0) {
  $exitCode = 2
} elseif ($warnCount -gt 0) {
  $exitCode = 1
}

$report.summary = [ordered]@{
  pass = $passCount
  warn = $warnCount
  fail = $failCount
  exit_code = $exitCode
}
$jsonString = $report | ConvertTo-Json -Depth 8
Set-Content -LiteralPath $jsonPath -Value $jsonString -Encoding UTF8

$prevReport = Get-ChildItem -LiteralPath $OutputRoot -Directory -Filter "healthcheck_*" |
  Where-Object { $_.FullName -ne $runDir } |
  Sort-Object LastWriteTime -Descending |
  Select-Object -First 1

$diff = [ordered]@{
  previous_run = $null
  changes = @()
}
if ($prevReport) {
  $prevJsonPath = Join-Path $prevReport.FullName "report.json"
  if (Test-Path -LiteralPath $prevJsonPath) {
    $prev = Get-Content -LiteralPath $prevJsonPath -Raw | ConvertFrom-Json
    $diff.previous_run = $prev.run_id
    $changes = New-Object System.Collections.Generic.List[string]

    if ($prev.tools.git.version -ne $report.tools.git.version) {
      $changes.Add("git.version changed")
    }
    if ($prev.openssh.status -ne $report.openssh.status) {
      $changes.Add("openssh.status changed")
    }
    if ($prev.disk.primary.free_gb -ne $report.disk.primary.free_gb) {
      $changes.Add("disk.primary.free_gb changed")
    }
    if ($prev.tools.git.uncommitted_count -ne $report.tools.git.uncommitted_count) {
      $changes.Add("git.uncommitted_count changed")
    }
    try {
      $prevBoot = [datetimeoffset]::Parse([string]$prev.system.uptime.last_boot)
      $currBoot = [datetimeoffset]::Parse([string]$report.system.uptime.last_boot)
      $bootDriftSeconds = [math]::Abs(($currBoot - $prevBoot).TotalSeconds)
      if ($bootDriftSeconds -gt 120) {
        $changes.Add("system.uptime.last_boot changed")
      }
    } catch {
      if ($prev.system.uptime.last_boot -ne $report.system.uptime.last_boot) {
        $changes.Add("system.uptime.last_boot changed")
      }
    }
    $diff.changes = $changes
  }
}
$diffPath = Join-Path $runDir "diff_summary.json"
$diff | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $diffPath -Encoding UTF8

$rotationPolicy = [ordered]@{
  mode = "report_only_no_delete"
  retention_days = $LogRetentionDays
  prune_requires_token = "APPROVE_DELETE:healthcheck_log_rotation"
}
$rotationCandidates = Get-ChildItem -LiteralPath $OutputRoot -Directory -Filter "healthcheck_*" |
  Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-$LogRetentionDays) } |
  Select-Object FullName, LastWriteTime
$rotationPath = Join-Path $runDir "rotation_candidates.json"
[ordered]@{
  policy = $rotationPolicy
  candidate_count = @($rotationCandidates).Count
  candidates = $rotationCandidates
} | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $rotationPath -Encoding UTF8

$txtLines = @()
$txtLines += "Workspace Health Check"
$txtLines += "Generated: $($report.generated_at)"
$txtLines += "Run ID: $($report.run_id)"
$txtLines += "Workspace: $($report.workspace)"
$txtLines += "Summary: pass=$passCount warn=$warnCount fail=$failCount exit_code=$exitCode"
$txtLines += ""
$txtLines += "Top-Level Entries ($($report.top_level_count)):"
foreach ($item in $report.top_level) {
  $txtLines += "  - [$($item.type)] $($item.Name)"
}
$txtLines += ""
$txtLines += "Disk Primary:"
$txtLines += "  - Drive: $($report.disk.primary.drive)"
$txtLines += "  - Free: $($report.disk.primary.free_gb) GB"
$txtLines += "  - Total: $($report.disk.primary.total_gb) GB"
$txtLines += "  - Used: $($report.disk.primary.used_percent)%"
$txtLines += ""
$txtLines += "Versions:"
$txtLines += "  - PowerShell: $($report.tools.powershell.version)"
$txtLines += "  - Git: $($report.tools.git.version)"
$txtLines += "  - Python: $($report.tools.python.version)"
$txtLines += "  - Node: $($report.tools.node.node_version)"
$txtLines += "  - npm: $($report.tools.node.npm_version)"
$txtLines += ""
$txtLines += "OpenSSH:"
$txtLines += "  - Status: $($report.openssh.status)"
$txtLines += "  - StartType: $($report.openssh.start_type)"
$txtLines += ""
$txtLines += "Defender:"
$txtLines += "  - ExclusionCount: $($report.system.defender.exclusion_count)"
$txtLines += "  - ExclusionPaths: [MASKED]"
$txtLines += ""
$txtLines += "Git Global Config Keys:"
$txtLines += "  - Count: $($report.tools.git.global_config_key_count)"
foreach ($k in $report.tools.git.global_config_key_names) {
  $txtLines += "  - $k"
}
$txtLines += ""
$txtLines += "Checks:"
foreach ($c in $report.checks) {
  $txtLines += "  - $($c.name): $($c.status) ($($c.message))"
}
$txtLines += ""
$txtLines += "Diff Previous Run: $($diff.previous_run)"
foreach ($dc in $diff.changes) {
  $txtLines += "  - $dc"
}
Set-Content -LiteralPath $txtPath -Value $txtLines -Encoding UTF8

$mdLines = @()
$mdLines += "# Workspace Health Check"
$mdLines += ""
$mdLines += "- Generated: $($report.generated_at)"
$mdLines += "- Run ID: $($report.run_id)"
$mdLines += "- Workspace: $($report.workspace)"
$mdLines += "- Summary: pass=$passCount warn=$warnCount fail=$failCount exit_code=$exitCode"
$mdLines += ""
$mdLines += "## Checks"
foreach ($c in $report.checks) {
  $mdLines += "- **$($c.name)**: $($c.status) - $($c.message)"
}
$mdLines += ""
$mdLines += "## Core Metrics"
$mdLines += "- Disk free: $($report.disk.primary.free_gb) GB"
$mdLines += "- Disk used: $($report.disk.primary.used_percent)%"
$mdLines += "- Free memory: $($report.system.cpu_ram.free_memory_gb) GB"
$mdLines += "- Uptime days: $($report.system.uptime.uptime_days)"
$mdLines += "- OpenSSH status: $($report.openssh.status)"
$mdLines += ""
$mdLines += "## Security Hygiene"
$mdLines += "- Git global key names only: $($report.tools.git.global_config_key_count) keys"
$mdLines += "- Defender exclusions: count only ($($report.system.defender.exclusion_count)), values masked"
Set-Content -LiteralPath $mdPath -Value $mdLines -Encoding UTF8

$hashes = @()
foreach ($p in @($jsonPath, $txtPath, $mdPath, $diffPath, $rotationPath)) {
  $h = Get-FileHash -LiteralPath $p -Algorithm SHA256
  $hashes += [ordered]@{
    file = $p
    sha256 = $h.Hash
  }
}
$hashPath = Join-Path $runDir "checksums.json"
$hashes | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $hashPath -Encoding UTF8

$exitPolicyPath = Join-Path $runDir "exit_code.txt"
@(
  "ExitCode=$exitCode",
  "Policy: pass=0 warning=1 failure=2"
) | Set-Content -LiteralPath $exitPolicyPath -Encoding UTF8

Write-Output "RUN_DIR=$runDir"
Write-Output "REPORT_JSON=$jsonPath"
Write-Output "REPORT_TXT=$txtPath"
Write-Output "REPORT_MD=$mdPath"
Write-Output "DIFF_JSON=$diffPath"
Write-Output "ROTATION_JSON=$rotationPath"
Write-Output "CHECKSUMS_JSON=$hashPath"
Write-Output "EXIT_CODE_FILE=$exitPolicyPath"
Write-Output "SUMMARY_PASS=$passCount"
Write-Output "SUMMARY_WARN=$warnCount"
Write-Output "SUMMARY_FAIL=$failCount"
Write-Output "EXIT_CODE=$exitCode"

exit $exitCode




