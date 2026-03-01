param(
    [string]$Out = "reports/stability_core/CLEANUP_DELIVERY_MANIFEST_2026-03-01.md",
    [string]$Base = "origin/main"
)

$ErrorActionPreference = "Stop"

$branch = (& git branch --show-current).Trim()
$lr = (& git rev-list --left-right --count "$Base...HEAD").Trim() -split "\s+"
$behind = [int]$lr[0]
$ahead = [int]$lr[1]
$now = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

$recent = & git log --oneline -n 20

$keyFiles = @(
    "scripts/ops_cleanup_publish.ps1",
    "scripts/finalize_cleanup_publish.ps1",
    "scripts/preflight_cleanup_publish.ps1",
    "scripts/publish_cleanup_pr_when_online.ps1",
    "scripts/update_publish_readiness.ps1",
    "scripts/cleanup_publish_status.ps1",
    "scripts/install_cleanup_publish_tasks.ps1",
    "scripts/uninstall_cleanup_publish_tasks.ps1",
    "tools/cleanup_temp_artifacts.ps1",
    "docs/runbooks/FINALIZE_CLEANUP_BRANCH_WHEN_ONLINE.md",
    "docs/runbooks/PR_DRAFT_CLEANUP_QUALITY_GATE_BASIS.md",
    "docs/runbooks/CLEANUP_PUBLISH_TASKS.md",
    "docs/runbooks/PUBLISH_CLEANUP_PR_WHEN_ONLINE.md",
    "reports/stability_core/PUBLISH_READINESS_2026-03-01.md",
    "reports/stability_core/CLEANUP_EXECUTION_STATUS_2026-03-01.md"
)

$lines = @()
$lines += "# Cleanup Delivery Manifest (2026-03-01)"
$lines += ""
$lines += "- Generated: $now"
$lines += "- Branch: $branch"
$lines += "- Ahead: $ahead"
$lines += "- Behind: $behind"
$lines += ""
$lines += "## Recent Commits"
$lines += '```text'
$lines += $recent
$lines += '```'
$lines += ""
$lines += "## Key Artifacts"
foreach ($f in $keyFiles) {
    $exists = Test-Path -LiteralPath $f
    $mark = if ($exists) { "OK" } else { "MISSING" }
    $lines += "- [$mark] $f"
}

Set-Content -Path $Out -Value $lines -Encoding UTF8
Write-Host "Manifest updated: $Out"
