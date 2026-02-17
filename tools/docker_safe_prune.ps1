param(
  [switch]$Apply,
  [int]$KeepHours = 72
)

$ErrorActionPreference = "Stop"

$mode = if ($Apply) { "apply" } else { "dry_run" }
Write-Output "mode=$mode"
Write-Output "keep_hours=$KeepHours"

if (-not $Apply) {
  docker system df
  Write-Output "next_command=docker image prune -a --filter `"until=${KeepHours}h`""
  Write-Output "next_command=docker container prune --filter `"until=${KeepHours}h`""
  exit 0
}

docker image prune -a --force --filter "until=${KeepHours}h" | Out-Null
docker container prune --force --filter "until=${KeepHours}h" | Out-Null
docker network prune --force | Out-Null
docker system df
