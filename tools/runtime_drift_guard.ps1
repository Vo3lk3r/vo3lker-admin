param(
    [ValidateSet("status", "quarantine")]
    [string]$Mode = "status",
    [string]$TargetFile = "config/sovereign_mesh.json"
)

$ErrorActionPreference = "Stop"

function Test-GitAvailable {
    if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    throw "git wurde nicht gefunden."
    }
}

function Get-RepoRoot {
    $root = (& git rev-parse --show-toplevel).Trim()
    if (-not $root) {
        throw "Kein Git-Repository erkannt."
    }
    return $root
}

function Test-TrackedFileChanged {
    param([string]$Path)
    $lines = & git status --porcelain=v1 -- $Path
    return [bool]($lines -and $lines.Trim().Length -gt 0)
}

Test-GitAvailable
$repoRoot = Get-RepoRoot
Set-Location $repoRoot

$isChanged = Test-TrackedFileChanged -Path $TargetFile
$timestamp = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")

if ($Mode -eq "status") {
    if ($isChanged) {
        Write-Output "[$timestamp] Runtime-Drift erkannt: $TargetFile"
        exit 0
    }
    Write-Output "[$timestamp] Kein Runtime-Drift erkannt: $TargetFile"
    exit 0
}

if (-not $isChanged) {
    Write-Output "[$timestamp] Keine Quarantaene noetig: $TargetFile ist unveraendert."
    exit 0
}

$stashMessage = "runtime-drift-guard: $TargetFile $(Get-Date -Format 'yyyy-MM-dd_HH-mm-ss')"
& git stash push -m $stashMessage -- $TargetFile | Out-Null

$stillChanged = Test-TrackedFileChanged -Path $TargetFile
if ($stillChanged) {
    throw "Quarantaene fehlgeschlagen: $TargetFile ist weiterhin geaendert."
}

Write-Output "[$timestamp] Quarantaene erfolgreich: $TargetFile wurde gestashed."
