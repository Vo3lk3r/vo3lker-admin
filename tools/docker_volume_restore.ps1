param(
  [string]$Volume = "",
  [string]$Archive = ""
)

$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($Volume)) {
  throw "volume_required: pass -Volume <docker_volume_name>"
}
if ([string]::IsNullOrWhiteSpace($Archive) -or -not (Test-Path -LiteralPath $Archive)) {
  throw "archive_missing: pass -Archive <path_to_tgz>"
}

$archiveFull = (Resolve-Path -LiteralPath $Archive).Path
$archiveDir = Split-Path -Parent $archiveFull
$archiveName = Split-Path -Leaf $archiveFull

$cmd = "docker run --rm -v ${Volume}:/target -v `"$archiveDir`":/backup busybox sh -c `"cd /target && tar xzf /backup/$archiveName`""
& pwsh -NoProfile -Command $cmd | Out-Null

Write-Output "restore_done=true"
Write-Output "volume=$Volume"
Write-Output "archive=$archiveFull"
