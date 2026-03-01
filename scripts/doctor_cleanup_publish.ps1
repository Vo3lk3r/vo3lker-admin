param(
    [string]$Branch = "chore/cleanup-quality-gate-basis",
    [string]$Base = "origin/main",
    [switch]$Json
)

$ErrorActionPreference = "Stop"

function Emit($name, $ok, $detail) {
    if ($Json) { return }
    $state = if ($ok) { "OK" } else { "FAIL" }
    Write-Host ("[{0}] {1}: {2}" -f $state, $name, $detail)
}

$results = [ordered]@{}

$current = (& git branch --show-current).Trim()
$lr = (& git rev-list --left-right --count "$Base...HEAD").Trim() -split "\s+"
$behind = [int]$lr[0]
$ahead = [int]$lr[1]

$branchOk = ($current -eq $Branch)
$aheadOk = ($behind -eq 0 -and $ahead -ge 0)
Emit "Branch" $branchOk "current=$current expected=$Branch"
Emit "AheadBehind" $aheadOk "behind=$behind ahead=$ahead"
$results["branch"] = @{ ok = $branchOk; current = $current; expected = $Branch }
$results["aheadBehind"] = @{ ok = $aheadOk; ahead = $ahead; behind = $behind }

& gh auth status *> $null
$ghOk = ($LASTEXITCODE -eq 0)
Emit "GhAuth" $ghOk "exit=$LASTEXITCODE"
$results["ghAuth"] = @{ ok = $ghOk; exitCode = $LASTEXITCODE }

try {
    $net = Test-NetConnection -ComputerName github.com -Port 443 -WarningAction SilentlyContinue
    $netOk = [bool]$net.TcpTestSucceeded
}
catch {
    $netOk = $false
}
Emit "GitHub443" $netOk "github.com:443"
$results["github443"] = @{ ok = $netOk }

foreach ($task in @("TempArtifactCleanup", "CleanupPublishStatusDaily")) {
    & "C:\Windows\System32\schtasks.exe" /Query /TN $task *> $null
    $taskOk = ($LASTEXITCODE -eq 0)
    Emit "Task:$task" $taskOk "query_exit=$LASTEXITCODE"
    $results["task:$task"] = @{ ok = $taskOk; exitCode = $LASTEXITCODE }
}

if ($Json) {
    $results | ConvertTo-Json -Depth 4
}
