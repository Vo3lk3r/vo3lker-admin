param(
  [Parameter(Mandatory = $true)][string]$TaskId,
  [Parameter(Mandatory = $true)][string]$Root
)

$ErrorActionPreference = "Stop"

$runnersFile = Join-Path $Root "01_CORE\runners\runners.json"
$logFile = Join-Path $Root "01_CORE\monitoring\logs\runner.log"

function Get-Now { return (Get-Date -Format o) }
function Load-Json($Path, $Default) {
  if (-not (Test-Path $Path)) { return $Default }
  try { return (Get-Content $Path -Raw | ConvertFrom-Json) } catch { return $Default }
}

$rows = @(Load-Json -Path $runnersFile -Default @())
$runner = $rows | Where-Object { $_.id -eq "repo_guardian_runner" } | Select-Object -First 1
if (-not $runner) {
  $runner = [pscustomobject]@{ id = "repo_guardian_runner"; state = "idle"; last_update = ""; last_result = "none" }
  $rows += $runner
}

$runner.state = "running"
$runner.last_update = Get-Now
$runner.last_result = "task=$TaskId"
$rows | ConvertTo-Json -Depth 8 | Set-Content -Path $runnersFile -Encoding UTF8
Start-Sleep -Milliseconds 200
$runner.state = "idle"
$runner.last_update = Get-Now
$runner.last_result = "done:$TaskId"
$rows | ConvertTo-Json -Depth 8 | Set-Content -Path $runnersFile -Encoding UTF8

Add-Content -Path $logFile -Value "$(Get-Now) runner=repo_guardian_runner task=$TaskId result=done"
exit 0
