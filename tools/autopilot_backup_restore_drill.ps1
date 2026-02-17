param(
  [string]$OutJson = "output/autopilot/backup_restore_drill.json",
  [string]$OutMd = "output/autopilot/backup_restore_drill.md",
  [switch]$DryRun
)

$ErrorActionPreference = "Stop"
$repo = (Resolve-Path -LiteralPath "$PSScriptRoot\..").Path
$outJsonPath = Join-Path $repo $OutJson
$outMdPath = Join-Path $repo $OutMd

$backupDir = Join-Path $repo "output\autopilot\docker_backups"
$archives = @()
if (Test-Path -LiteralPath $backupDir) {
  $archives = Get-ChildItem -LiteralPath $backupDir -Filter "*.tgz" -File | Sort-Object LastWriteTime -Descending
}

$dockerOk = $false
try {
  docker info | Out-Null
  $dockerOk = $true
}
catch {
  $dockerOk = $false
}

$status = "pass"
$findings = @()
if (-not $dockerOk) {
  $status = "warn"
  $findings += "docker_unavailable"
}
if ($archives.Count -eq 0) {
  $status = "warn"
  $findings += "no_backup_archives_found"
}

$payload = [ordered]@{
  status = $status
  dry_run = [bool]$DryRun
  docker_ok = $dockerOk
  backup_dir = $backupDir
  backup_archives_found = $archives.Count
  latest_backup = $(if ($archives.Count -gt 0) { $archives[0].FullName } else { $null })
  findings = $findings
  recommended_next = @(
    "pwsh ./tools/docker_volume_backup.ps1 -Volume <volume>",
    "pwsh ./tools/docker_volume_restore.ps1 -Volume <volume> -Archive <path>"
  )
}

$outDir = Split-Path -Parent $outJsonPath
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$payload | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $outJsonPath -Encoding utf8

@"
# Backup Restore Drill
- status: $($payload.status)
- dry_run: $($payload.dry_run)
- docker_ok: $($payload.docker_ok)
- backup_archives_found: $($payload.backup_archives_found)
- latest_backup: $($payload.latest_backup)
- findings: $($payload.findings -join ', ')

## Next
- $($payload.recommended_next[0])
- $($payload.recommended_next[1])
"@ | Set-Content -LiteralPath $outMdPath -Encoding utf8

Write-Output ("backup_restore_drill_json=" + $outJsonPath)
Write-Output ("backup_restore_drill_md=" + $outMdPath)
