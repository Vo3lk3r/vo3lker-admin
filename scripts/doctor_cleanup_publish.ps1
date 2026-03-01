param(
    [string]$Branch = "chore/cleanup-quality-gate-basis",
    [string]$Base = "origin/main"
)

$ErrorActionPreference = "Stop"

function Emit($name, $ok, $detail) {
    $state = if ($ok) { "OK" } else { "FAIL" }
    Write-Host ("[{0}] {1}: {2}" -f $state, $name, $detail)
}

$current = (& git branch --show-current).Trim()
$lr = (& git rev-list --left-right --count "$Base...HEAD").Trim() -split "\s+"
$behind = [int]$lr[0]
$ahead = [int]$lr[1]

Emit "Branch" ($current -eq $Branch) "current=$current expected=$Branch"
Emit "AheadBehind" ($behind -eq 0 -and $ahead -ge 0) "behind=$behind ahead=$ahead"

& gh auth status *> $null
Emit "GhAuth" ($LASTEXITCODE -eq 0) "exit=$LASTEXITCODE"

try {
    $net = Test-NetConnection -ComputerName github.com -Port 443 -WarningAction SilentlyContinue
    $netOk = [bool]$net.TcpTestSucceeded
}
catch {
    $netOk = $false
}
Emit "GitHub443" $netOk "github.com:443"

foreach ($task in @("TempArtifactCleanup", "CleanupPublishStatusDaily")) {
    & "C:\Windows\System32\schtasks.exe" /Query /TN $task *> $null
    Emit "Task:$task" ($LASTEXITCODE -eq 0) "query_exit=$LASTEXITCODE"
}
