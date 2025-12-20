param(
  [switch]$CommitLeftovers,
  [string]$Tag = "autopilot-v1.0.0",
  [string]$TagMessage = "Autopilot Production v1",
  [switch]$NoTag,
  [switch]$NoPush
)

$ErrorActionPreference = "Stop"

function Say($msg) { Write-Host ("`n=== " + $msg + " ===") -ForegroundColor Cyan }
function Run($cmd) {
  Write-Host ("`n> " + $cmd) -ForegroundColor DarkGray
  & pwsh -NoProfile -ExecutionPolicy Bypass -Command $cmd
  if ($LASTEXITCODE -ne 0) { throw "Command failed (exit $LASTEXITCODE): $cmd" }
}

function RunFile($file, $args) {
  $argStr = ($args -join " ")
  Write-Host ("`n> pwsh -File $file $argStr") -ForegroundColor DarkGray
  & pwsh -NoProfile -ExecutionPolicy Bypass -File $file @args
  if ($LASTEXITCODE -ne 0) { throw "Command failed (exit $LASTEXITCODE): $file $argStr" }
}

Say "Preflight: repo root + git status"
Run "git rev-parse --show-toplevel | Out-Host"
Run "git status"

Say "Optional: commit leftovers separately (keeps release commit clean)"
if ($CommitLeftovers) {
  $leftovers = @("powershell.instructions.md", "python.instructions.md", "AGENTS.md", "RunStep.ps1", "test_doctor.py")

  $toAdd = @()
  foreach ($p in $leftovers) { if (Test-Path $p) { $toAdd += $p } }

  if ($toAdd.Count -gt 0) {
    Run ("git add " + ($toAdd -join " "))
    $staged = (& git diff --cached --name-only)
    if ($staged) {
      Run 'git commit -m "chore: add ops instructions and agent docs"'
    } else {
      Write-Host "No staged leftovers to commit." -ForegroundColor Yellow
    }
  } else {
    Write-Host "No leftover paths found to add." -ForegroundColor Yellow
  }
} else {
  Write-Host "Skipping leftovers commit." -ForegroundColor Yellow
}

Say "Run: verify smoke + CI"
RunFile ".\vo3lkr.ps1" @("verify","-Smoke","-CI")

Say "Run: scheduled autopilot (Statepack)"
RunFile ".\tools\run_autopilot_scheduled.ps1" @("-Statepack")

Say "Run: dashboard render (HTML should always be produced)"
$repoRoot = (Get-Location).Path
RunFile ".\tools\autopilot_dashboard.ps1" @("-RepoRoot",$repoRoot)

Say "Run: supportpack verify + build statepack"
if (Test-Path ".\tools\supportpack.ps1") {
  RunFile ".\tools\supportpack.ps1" @("-Verify","-Smoke","-CI","-BuildStatepack")
} elseif (Test-Path ".\supportpack.ps1") {
  RunFile ".\supportpack.ps1" @("-Verify","-Smoke","-CI","-BuildStatepack")
} else {
  Write-Host "supportpack.ps1 not found (skipping)." -ForegroundColor Yellow
}

Say "Tag release (optional)"
if (-not $NoTag) {
  $existing = (& git tag -l $Tag)
  if ($existing) {
    Write-Host "Tag '$Tag' already exists (skipping tag creation)." -ForegroundColor Yellow
  } else {
    Run ("git tag -a " + $Tag + ' -m "' + $TagMessage + '"')
  }
} else {
  Write-Host "Skipping tag creation due to -NoTag." -ForegroundColor Yellow
}

Say "Push (optional)"
if (-not $NoPush) {
  Run "git push"
  if (-not $NoTag) { Run "git push --tags" }
} else {
  Write-Host "Skipping push due to -NoPush." -ForegroundColor Yellow
}

Say "DONE"
Write-Host "If anything failed, the error above is the blocking step. Fix -> rerun this script." -ForegroundColor Green
