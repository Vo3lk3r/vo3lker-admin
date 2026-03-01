param(
    [string]$Branch = "",
    [string]$Base = "origin/main",
    [string]$Out = "reports/stability_core/PUBLISH_READINESS_2026-03-01.md"
)

$ErrorActionPreference = "Stop"

$current = (& git branch --show-current).Trim()
if (-not $Branch) {
    $Branch = $current
}
$lrRaw = (& git rev-list --left-right --count "$Base...HEAD").Trim()
$parts = $lrRaw -split "\s+"
$behind = [int]$parts[0]
$ahead = [int]$parts[1]

& gh auth status *> $null
$ghOk = ($LASTEXITCODE -eq 0)

try {
    $net = Test-NetConnection -ComputerName github.com -Port 443 -WarningAction SilentlyContinue
    $netOk = [bool]$net.TcpTestSucceeded
}
catch {
    $netOk = $false
}

$ready = ($current -eq $Branch -and $behind -eq 0 -and $ahead -gt 0 -and $ghOk -and $netOk)
$today = Get-Date -Format "yyyy-MM-dd"

$lines = @()
$lines += "# Publish Readiness ($today)"
$lines += ""
$lines += "- Branch: $current"
$lines += "- Ahead: $ahead"
$lines += "- Behind: $behind"
$lines += "- gh_auth_ok: $ghOk"
$lines += "- network_github_443_ok: $netOk"
$lines += "- ready_to_publish: $ready"
$lines += ""
$lines += "## Commands"
$lines += '```powershell'
$lines += "gh auth login -h github.com"
$lines += "git push -u origin $Branch"
$lines += "pwsh ./scripts/finalize_cleanup_publish.ps1"
$lines += '```'

Set-Content -Path $Out -Value $lines -Encoding UTF8
Write-Host "Report updated: $Out"
