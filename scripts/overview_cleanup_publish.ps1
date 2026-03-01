param(
    [string]$Base = "origin/main"
)

$ErrorActionPreference = "Stop"

$branch = (& git branch --show-current).Trim()
$lr = (& git rev-list --left-right --count "$Base...HEAD").Trim() -split "\s+"
$behind = [int]$lr[0]
$ahead = [int]$lr[1]

Write-Host "== Cleanup Publish Overview =="
Write-Host "Branch: $branch"
Write-Host "Ahead/Behind vs ${Base}: $ahead/$behind"

foreach ($task in @("TempArtifactCleanup", "CleanupPublishStatusDaily", "LocalStateBackupDaily")) {
    & "C:\Windows\System32\schtasks.exe" /Query /TN $task *> $null
    $ok = ($LASTEXITCODE -eq 0)
    $state = if ($ok) { "OK" } else { "MISSING" }
    Write-Host ("Task {0}: {1}" -f $task, $state)
}

$readiness = "reports/stability_core/PUBLISH_READINESS_2026-03-01.md"
if (Test-Path -LiteralPath $readiness) {
    Write-Host ""
    Write-Host "-- Readiness Snapshot --"
    Get-Content -LiteralPath $readiness -TotalCount 10
}

$manifest = "reports/stability_core/CLEANUP_DELIVERY_MANIFEST_2026-03-01.md"
if (Test-Path -LiteralPath $manifest) {
    Write-Host ""
    Write-Host "-- Delivery Manifest Head --"
    Get-Content -LiteralPath $manifest -TotalCount 10
}
