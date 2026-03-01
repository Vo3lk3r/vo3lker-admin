param(
    [string]$Branch = "chore/cleanup-quality-gate-basis",
    [string]$Base = "origin/main"
)

$ErrorActionPreference = "Stop"

function Write-Check {
    param([string]$Name, [bool]$Ok, [string]$Info)
    $state = if ($Ok) { "OK" } else { "FAIL" }
    Write-Host ("[{0}] {1} - {2}" -f $state, $Name, $Info)
}

$allOk = $true

# 1) branch check
$current = (& git branch --show-current).Trim()
$okBranch = ($current -eq $Branch)
Write-Check "Branch" $okBranch "current=$current expected=$Branch"
if (-not $okBranch) { $allOk = $false }

# 2) ahead/behind check
$lr = (& git rev-list --left-right --count "$Base...HEAD").Trim()
$parts = $lr -split "\s+"
$behind = [int]$parts[0]
$ahead = [int]$parts[1]
$okAhead = ($behind -eq 0 -and $ahead -gt 0)
Write-Check "AheadStatus" $okAhead "behind=$behind ahead=$ahead"
if (-not $okAhead) { $allOk = $false }

# 3) gh auth check
& gh auth status | Out-Null
$ghCode = $LASTEXITCODE
$okGh = ($ghCode -eq 0)
Write-Check "GhAuth" $okGh "exit=$ghCode"
if (-not $okGh) { $allOk = $false }

# 4) network check
try {
    $r = Test-NetConnection -ComputerName "github.com" -Port 443 -WarningAction SilentlyContinue
    $okNet = [bool]$r.TcpTestSucceeded
}
catch {
    $okNet = $false
}
Write-Check "Network443" $okNet "github.com:443"
if (-not $okNet) { $allOk = $false }

if ($allOk) {
    Write-Host "READY: push + PR can be executed."
    Write-Host "Next: pwsh ./scripts/publish_cleanup_pr_when_online.ps1"
    exit 0
}

Write-Host "NOT READY: fix failed checks first."
Write-Host "Suggested steps:"
Write-Host "  1) gh auth login -h github.com"
Write-Host "  2) verify network access to github.com:443"
Write-Host "  3) rerun: pwsh ./scripts/preflight_cleanup_publish.ps1"
exit 2
