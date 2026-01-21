[CmdletBinding()]
param(
  [Parameter(Position = 0)]
  [ValidateSet('audit', 'bootstrap', 'verify', 'autopilot', 'paths', 'cleanup', 'help', 'doctor', 'doctor:install', 'meta:governor', 'kill-agents', 'nightly')]
  [string]$Command = 'help',

  [switch]$Overwrite,

  # cleanup flags
  [switch]$Plan,
  [switch]$IUnderstand,
  [switch]$IncludeVenv,
  [switch]$IncludeNodeModules,
  [switch]$IncludeReports,
  [switch]$IncludeOutput,

  # verify flags
  [switch]$SkipVenv,
  [switch]$SkipDeps,
  [switch]$SkipCompile,
  [switch]$SkipTests,
  [switch]$Smoke,
  [switch]$SkipAudit,
  [switch]$SkipStatepack,
  [switch]$Daily,
  [switch]$Warmup,
  [Nullable[bool]]$StrictGate,

  # autopilot flags
  [switch]$Verify,
  [switch]$SkipVerify,
  [switch]$Statepack,
  # mirror verify semantics for autopilot (conflicts with -Statepack)
  [switch]$SkipDaily,
  [switch]$Ingest,
  [string[]]$Connectors,
  [switch]$Content,
  [int]$ContentLimit,
  [switch]$ContentNext,
  [Nullable[bool]]$CasePack,
  [string]$CaseId,
  [switch]$ComplianceSnapshot,
  [string]$SnapshotMode,
  [string]$DateFrom,
  [string]$DateTo,
  [string]$SnapshotOut,
  [switch]$BuildStatepack,
  [switch]$BuildSupportpack,
  [switch]$DryRun,
  [string]$Date,
  [string]$Config,
  [string]$SsoTRoot,
  [switch]$Reprocess,
  [int]$Limit,
  [string]$Only,
  [switch]$NoDigest,
  [switch]$Json,

  # doctor flags
  [switch]$ScanLargeFiles,
  [int]$LargeFileThresholdMB = 50,

  [Alias('Input')]
  [string]$InputPath = 'data/input.txt',
  [string]$Out = 'output',
  [string]$StatepackOut = 'exports',
  [string]$StatepackPrefix = 'VO3LK3R_STATEPACK',
  [switch]$CI
)

$ErrorActionPreference = 'Stop'

# Resolve robust pwsh executable (bypass aliases/broken wrappers)
$PwshExe = 'pwsh'
try {
  $realPwsh = (Get-Command -Type Application pwsh -ErrorAction SilentlyContinue).Source
  if ($realPwsh) { $PwshExe = $realPwsh }
}
catch {}

# --- Module Imports ---
$modulesDir = Join-Path $PSScriptRoot 'tools\modules'
$modules = @(
  'Vo3lkrCore.psm1',
  'FolderSpecModule.psm1',
  'BootstrapModule.psm1',
  'VerifyModule.psm1',
  'AuditModule.psm1',
  'AutopilotModule.psm1',
  'CleanupModule.psm1',
  'DoctorModule.psm1',
  'DoctorInstallModule.psm1',
  'GovernorModule.psm1',
  'NightlyModule.psm1'
)

foreach ($mod in $modules) {
  $modPath = Join-Path $modulesDir $mod
  if (Test-Path $modPath) {
    Import-Module $modPath -Force -ErrorAction SilentlyContinue
  }
}

# Initialize FolderSpec
if (Get-Command Get-Vo3lkrFolderSpec -ErrorAction SilentlyContinue) {
  $FolderSpec = Get-Vo3lkrFolderSpec
}
else {
  # Fallback for legacy structure or if module is missing
  $folderSpecPath = Join-Path $PSScriptRoot 'vo3lkr_folders.ps1'
  if (Test-Path -LiteralPath $folderSpecPath) {
    . $folderSpecPath
    $FolderSpec = Get-Vo3lkrFolderSpec
  }
  else {
    throw "Critical: FolderSpec not found."
  }
}

Import-Module (Join-Path $PSScriptRoot 'tools\modules\Vo3lkrCore.psm1') -Force
Import-Module (Join-Path $PSScriptRoot 'tools\modules\AuditModule.psm1') -Force
Import-Module (Join-Path $PSScriptRoot 'tools\modules\BootstrapModule.psm1') -Force
Import-Module (Join-Path $PSScriptRoot 'tools\modules\CleanupModule.psm1') -Force
Import-Module (Join-Path $PSScriptRoot 'tools\modules\VerifyModule.psm1') -Force
Import-Module (Join-Path $PSScriptRoot 'tools\modules\AutopilotModule.psm1') -Force
Import-Module (Join-Path $PSScriptRoot 'tools\modules\DoctorModule.psm1') -Force
Import-Module (Join-Path $PSScriptRoot 'tools\modules\DoctorInstallModule.psm1') -Force
Import-Module (Join-Path $PSScriptRoot 'tools\modules\GovernorModule.psm1') -Force
Import-Module (Join-Path $PSScriptRoot 'tools\modules\NightlyModule.psm1') -Force

# Functions Get-RepoRoot, Try-Detect-Vo3lkrRoot, Assert-Vo3lkrRootOrExplain,
# New-DirectoryIfMissing, Mask-PathForSummary are imported from Vo3lkrCore.psm1


# Write-AutopilotRunRow is handled by AutopilotModule.psm1


# New-CanonicalAutopilotSummary is handled by AutopilotModule.psm1


# Invoke-ExternalOrThrow is imported from Vo3lkrCore.psm1


# Assert-PatchesSizeGuard and Write-TextFileWithBackup are imported from Vo3lkrCore.psm1


# Write-TextFile is imported from Vo3lkrCore.psm1


# New-SupportPack is imported from Vo3lkrCore.psm1

# Get-RegisterSchemaJson removed (moved to module/unused)

# Invoke-Audit is imported from AuditModule.psm1

# Invoke-Bootstrap is imported from BootstrapModule.psm1


# Get-VenvPythonPath is imported from Vo3lkrCore.psm1
# New-RepoVenvIfMissing is imported from Vo3lkrCore.psm1

# Invoke-Verify is imported from VerifyModule.psm1

# Resolve-AutopilotHome is handled by AutopilotModule.psm1

# Resolve-AutopilotDate is handled by AutopilotModule.psm1

# Resolve-AutopilotPaths is handled by AutopilotModule.psm1



# Ensure-AutopilotConfig is handled by AutopilotModule.psm1

# Invoke-AutopilotStatepack is handled by AutopilotModule.psm1
# Write-AutopilotSummary is handled by AutopilotModule.psm1
# Get-ContentQueueCounts is handled by AutopilotModule.psm1
# Get-CasepackCount is handled by AutopilotModule.psm1

$RepoRoot = Get-RepoRoot -ScriptRoot $PSScriptRoot
$DetectedVo3lkrRoot = Try-Detect-Vo3lkrRoot -RepoRoot $RepoRoot
Assert-Vo3lkrRootOrExplain -RepoRoot $RepoRoot -DetectedVo3lkrRoot $DetectedVo3lkrRoot

$Vo3lkrRoot = [System.IO.Path]::GetFullPath((Join-Path $RepoRoot 'Vo3lk3r'))
if ($DetectedVo3lkrRoot) {
  $Vo3lkrRoot = $DetectedVo3lkrRoot
}

switch ($Command) {
  'audit' { Invoke-Audit -Vo3lkrRoot $Vo3lkrRoot -RepoRoot $RepoRoot -FolderSpec $FolderSpec }
  'bootstrap' { Invoke-Bootstrap -Vo3lkrRoot $Vo3lkrRoot -RepoRoot $RepoRoot -Overwrite:$Overwrite }
  'verify' {
    $verifyParams = @{
      RepoRoot        = $RepoRoot
      Vo3lkrRoot      = $Vo3lkrRoot
      InputPath       = $InputPath
      Out             = $Out
      StatepackOut    = $StatepackOut
      StatepackPrefix = $StatepackPrefix
    }

    if ($SkipVenv) { $verifyParams.SkipVenv = $true }
    if ($SkipDeps) { $verifyParams.SkipDeps = $true }
    if ($SkipCompile) { $verifyParams.SkipCompile = $true }
    if ($SkipTests) { $verifyParams.SkipTests = $true }
    if ($Smoke) { $verifyParams.Smoke = $true }
    if ($SkipAudit) { $verifyParams.SkipAudit = $true }
    if ($SkipStatepack) { $verifyParams.SkipStatepack = $true }
    if ($CI) { $verifyParams.CI = $true }
    if ($Warmup) { $verifyParams.Warmup = $true }
    if ($null -ne $StrictGate) { $verifyParams.StrictGate = $StrictGate }

    Invoke-Verify @verifyParams
  }
  'autopilot' {
    $summary = Invoke-Autopilot `
      -RepoRoot $RepoRoot `
      -Vo3lkrRoot $Vo3lkrRoot `
      -ConfigPath $Config `
      -Verify:$Verify `
      -SkipVerify:$SkipVerify `
      -Statepack:$Statepack `
      -SkipDaily:$SkipDaily `
      -Ingest:$Ingest `
      -Connectors $Connectors `
      -Content:$Content `
      -ContentLimit $ContentLimit `
      -ContentNext:$ContentNext `
      -CasePack $CasePack `
      -CaseId $CaseId `
      -ComplianceSnapshot:$ComplianceSnapshot `
      -SnapshotMode $SnapshotMode `
      -DateFrom $DateFrom `
      -DateTo $DateTo `
      -SnapshotOut $SnapshotOut `
      -BuildStatepack:$BuildStatepack `
      -BuildSupportpack:$BuildSupportpack `
      -DryRun:$DryRun `
      -Date $Date `
      -Config $Config `
      -SsoTRoot $SsoTRoot `
      -StatepackOut $StatepackOut `
      -StatepackPrefix $StatepackPrefix `
      -Reprocess:$Reprocess `
      -Daily:$Daily `
      -Smoke:$Smoke `
      -StrictGate $StrictGate `
      -Json:$Json `
      -PassThru

    if ($summary.status -ne 'ok') {
      $exitCode = 1
      if ($summary.exit_codes -and $summary.exit_codes.autopilot) {
        $exitCode = $summary.exit_codes.autopilot
      }
      exit $exitCode
    }
  }
  'paths' {
    Write-Host "=== VO3LK3R PATHS ===" -ForegroundColor Cyan
    Write-Host "RepoRoot:   $RepoRoot" -ForegroundColor Cyan
    $det = '<none>'; if ($DetectedVo3lkrRoot) { $det = $DetectedVo3lkrRoot }
    Write-Host ("Detected:   {0}" -f $det) -ForegroundColor Cyan
    Write-Host "Vo3lkrRoot: $Vo3lkrRoot" -ForegroundColor Cyan

    if ($DetectedVo3lkrRoot) {
      Write-Host "Mode:       detected <Vo3lk3r> root (repo under 02_PROJECTS)" -ForegroundColor Green
    }
    else {
      Write-Host "Mode:       fallback (local Vo3lk3r folder)" -ForegroundColor Yellow
    }
  }
  'cleanup' {
    Invoke-Vo3lkrCleanup -RepoRoot $RepoRoot `
      -Plan:$Plan `
      -IUnderstand:$IUnderstand `
      -IncludeVenv:$IncludeVenv `
      -IncludeNodeModules:$IncludeNodeModules `
      -IncludeReports:$IncludeReports `
      -IncludeOutput:$IncludeOutput
  }
  'help' {
    Write-Host "vo3lkr.ps1" -ForegroundColor Cyan
    Write-Host "Usage:" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 audit" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 bootstrap [-Overwrite]" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 verify [-CI] [-StrictGate] [-SkipVenv | -SkipDeps | -SkipCompile | -SkipTests | -SkipAudit | -SkipStatepack] [-Input data/input.txt] [-Out output] [-StatepackOut exports] [-StatepackPrefix VO3LK3R_STATEPACK]" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 autopilot [-Verify] [-SkipVerify] [-SkipDaily] [-Statepack] [-SkipStatepack] [-Date YYYY-MM-DD] [-Config <path>] [-SsoTRoot <path>] [-Out <path>] [-Reprocess] [-Limit <n>] [-Only <msg_id>] [-NoDigest] [-Json]" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 paths" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 cleanup [-Plan] [-IUnderstand] [-IncludeOutput] [-IncludeReports] [-IncludeVenv] [-IncludeNodeModules]" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 doctor" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 doctor:install  # Setup Doctor to run at logon" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 meta:governor  # Run Meta Governor demo (venv auto-setup)" -ForegroundColor Cyan
  }
  'doctor' {
    Invoke-Vo3lkrDoctor -RepoRoot $RepoRoot -FolderSpec $FolderSpec -ScanLargeFiles:$ScanLargeFiles -LargeFileThresholdMB $LargeFileThresholdMB
  }
  'kill-agents' {
    Kill-OrphanedProcesses -Force
    exit 0
  }
  'doctor:install' {
    $exitCode = Invoke-DoctorInstall -RepoRoot $RepoRoot
    exit $exitCode
  }
  'meta:governor' {
    $exitCode = Invoke-MetaGovernor
    exit $exitCode
  }
  'nightly' {
    $exitCode = Invoke-Nightly -RepoRoot $RepoRoot
    exit $exitCode
  }
}
