<#
repo_hygiene.ps1
- Dry-run by default; use -Execute to perform actions.
- Moves known artifact folders to an external archive directory (timestamped).
- Cleans ignored files (git clean -fdX) and optionally runs git gc.
- Writes a small hygiene report to out\ops\ (ignored by .gitignore in your setup).

Usage:
  pwsh -NoProfile -ExecutionPolicy Bypass -File .\ops\repo_hygiene.ps1
  pwsh -NoProfile -ExecutionPolicy Bypass -File .\ops\repo_hygiene.ps1 -Execute
  pwsh -NoProfile -ExecutionPolicy Bypass -File .\ops\repo_hygiene.ps1 -Execute -DoGitGc

Optional:
  -RepoRoot "C:\path\to\repo"
  -ArchiveRoot "C:\path\to\archive"
#>

[CmdletBinding()]
param(
  [string]$RepoRoot = "",
  [string]$ArchiveRoot = "",
  [switch]$Execute,
  [switch]$DoGitGc,
  [switch]$SkipGitClean
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Resolve-RepoRoot {
  param([string]$RepoRootArg)
  if ($RepoRootArg) { return (Resolve-Path -LiteralPath $RepoRootArg).Path }

  # default: script is in ops\ ; repo root is parent of ops
  $root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..")).Path
  return $root
}

function Resolve-ArchiveRoot {
  param([string]$ArchiveRootArg, [string]$RepoRootResolved)
  if ($ArchiveRootArg) { return (Resolve-Path -LiteralPath $ArchiveRootArg -ErrorAction SilentlyContinue)?.Path ?? $ArchiveRootArg }

  # default: C:\Users\<you>\Vo3lk3r\_ARCHIVE\vo3lkr-setup-check
  $base = Join-Path $env:USERPROFILE "Vo3lk3r\_ARCHIVE\vo3lkr-setup-check"
  return $base
}

function Ensure-Dir([string]$p) {
  New-Item -ItemType Directory -Force -Path $p | Out-Null
}

function Write-ReportLine([string]$path, [string]$line) {
  $dir = Split-Path -Parent $path
  if ($dir -and -not (Test-Path -LiteralPath $dir)) {
    Ensure-Dir $dir
  }
  $line | Out-File -FilePath $path -Append -Encoding utf8
}

function Run([string]$cmd, [string]$workdir, [string]$reportPath) {
  Write-Host $cmd
  $old = Get-Location
  try {
    Set-Location $workdir
    $out = & pwsh -NoProfile -Command $cmd 2>&1
    foreach ($l in $out) { Write-ReportLine $reportPath $l }
    return $out
  } finally {
    Set-Location $old
  }
}

function Get-RoboBytesLine([string]$src, [string]$reportPath) {
  if (!(Test-Path -LiteralPath $src)) { return "MISSING`t$src" }

  $nullDir = Join-Path $env:TEMP "__rcnull"
  Ensure-Dir $nullDir

  # DO NOT use /NJS, we want the bytes summary.
  $out = robocopy $src $nullDir /L /S /XJ /R:0 /W:0 /NFL /NDL /NJH /NP 2>&1
  $bytesLine = ($out | Select-String -Pattern "^\s*Bytes\s*:" | Select-Object -First 1).Line
  if (!$bytesLine) { $bytesLine = ($out | Select-String -Pattern "Bytes" | Select-Object -Last 1).Line }
  if (!$bytesLine) { $bytesLine = "NO_BYTES_LINE" }

  Write-ReportLine $reportPath ("SIZE`t$src`t$bytesLine")
  return $bytesLine
}

function RoboMoveDir([string]$srcDir, [string]$dstDir, [switch]$executeFlag, [string]$reportPath) {
  if (!(Test-Path -LiteralPath $srcDir)) {
    Write-ReportLine $reportPath ("MOVE_SKIP`tMISSING`t$srcDir")
    return
  }

  if (-not $executeFlag) {
    Write-ReportLine $reportPath ("MOVE_DRYRUN`t$srcDir`t->`t$dstDir")
    return
  }

  Ensure-Dir $dstDir

  # Robocopy exit codes: 0-7 are generally success (including "some files skipped")
  $out = robocopy $srcDir $dstDir /MOVE /E /XJ /R:0 /W:0 /NFL /NDL /NJH /NJS /NP 2>&1
  foreach ($l in $out) { Write-ReportLine $reportPath ("ROBOCOPY`t$l") }

  $rc = $LASTEXITCODE
  Write-ReportLine $reportPath ("ROBOCOPY_EXITCODE`t$rc")
  if ($rc -ge 8) {
    throw "Robocopy move failed with exit code $rc for $srcDir -> $dstDir"
  }

  # remove leftover empty source dir if present
  if (Test-Path -LiteralPath $srcDir) {
    try {
      Remove-Item -LiteralPath $srcDir -Force -Recurse -ErrorAction SilentlyContinue
    } catch {}
  }

  Write-ReportLine $reportPath ("MOVE_OK`t$srcDir`t->`t$dstDir")
}

# ---------------- Main ----------------

$repo = Resolve-RepoRoot $RepoRoot
$arch = Resolve-ArchiveRoot $ArchiveRoot $repo

if (!(Test-Path -LiteralPath (Join-Path $repo ".git"))) {
  throw "Not a git repo (missing .git): $repo"
}

# protect against archiving into the repo by accident
$repoNorm = (Resolve-Path -LiteralPath $repo).Path.TrimEnd('\')
$archNorm = $arch
try { $archNorm = (Resolve-Path -LiteralPath $arch -ErrorAction SilentlyContinue).Path } catch {}
if ($archNorm -and $archNorm.TrimEnd('\').StartsWith($repoNorm, [System.StringComparison]::OrdinalIgnoreCase)) {
  throw "ArchiveRoot is inside RepoRoot (bad): RepoRoot=$repoNorm ArchiveRoot=$archNorm"
}

$ts = Get-Date -Format "yyyyMMdd_HHmmss"
$outOps = Join-Path $repo "out\ops"
Ensure-Dir $outOps
$report = Join-Path $outOps ("hygiene_report_{0}.txt" -f $ts)

Write-ReportLine $report ("repo:`t$repo")
Write-ReportLine $report ("archive:`t$arch")
Write-ReportLine $report ("timestamp:`t$ts")
Write-ReportLine $report ("mode:`t" + ($(if($Execute){"EXECUTE"}else{"DRYRUN"})))
Write-ReportLine $report ("----")

# Git context
Run "git rev-parse --abbrev-ref HEAD" $repo $report | Out-Null
Run "git status --porcelain=v1" $repo $report | Out-Null
Write-ReportLine $report ("----")

# Size snapshot (before)
$targets = @("reports","out","output","exports","backup")
$moveNow = @("reports","output","exports","backup")
$moveLast = @("out")
Write-ReportLine $report ("SIZES_BEFORE")
foreach ($t in $targets) {
  $p = Join-Path $repo $t
  $b = Get-RoboBytesLine $p $report
  Write-Host ("{0}: {1}" -f $t,$b)
}
Write-ReportLine $report ("----")

# Move artifacts to archive (defer "out" so report path stays valid)
Ensure-Dir $arch
foreach ($t in $moveNow) {
  $src = Join-Path $repo $t
  $dst = Join-Path $arch ("{0}_{1}" -f $t,$ts)
  RoboMoveDir $src $dst $Execute $report
}

Write-ReportLine $report ("----")

# Git clean ignored
if (-not $SkipGitClean) {
  if ($Execute) {
    Run "git clean -fdX" $repo $report | Out-Null
  } else {
    Run "git clean -ndX" $repo $report | Out-Null
  }
}

# Optional git gc
if ($DoGitGc) {
  if ($Execute) {
    Run "git gc --prune=now" $repo $report | Out-Null
  } else {
    Write-ReportLine $report ("GIT_GC_DRYRUN`t(skipped)")
  }
}

Write-ReportLine $report ("----")

# Size snapshot (after)
Write-ReportLine $report ("SIZES_AFTER")
foreach ($t in $targets) {
  $p = Join-Path $repo $t
  $b = Get-RoboBytesLine $p $report
  Write-Host ("{0}: {1}" -f $t,$b)
}

# Final status
Write-ReportLine $report ("----")
Run "git status --porcelain=v1" $repo $report | Out-Null

# Move "out" last so report file stays writable until the end.
if ($Execute) {
  foreach ($t in $moveLast) {
    $src = Join-Path $repo $t
    $dst = Join-Path $arch ("{0}_{1}" -f $t,$ts)
    Write-ReportLine $report ("MOVE_DEFERRED_START`t$src`t->`t$dst")
    RoboMoveDir $src $dst $Execute $report
  }
}

Write-Host ""
Write-Host ("Report written to: {0}" -f $report)
