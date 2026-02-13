param(
  [string]$Volume = "",
  [string]$OutDir = "output/docker_backups"
)

$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($Volume)) {
  throw "volume_required: pass -Volume <docker_volume_name>"
}

New-Item -ItemType Directory -Path $OutDir -Force | Out-Null
$ts = Get-Date -Format "yyyyMMdd_HHmmss"
$archive = Join-Path $OutDir "$Volume`_$ts.tgz"

$cmd = "docker run --rm -v ${Volume}:/source -v `"$((Resolve-Path $OutDir).Path)`":/backup busybox sh -c `"cd /source && tar czf /backup/$([IO.Path]::GetFileName($archive)) .`""
& pwsh -NoProfile -Command $cmd | Out-Null

Write-Output "backup_archive=$archive"
