param(
    [string]$OutDir = "docs/audit",
    [string]$MirrorDir = "",
    [switch]$Strict
)

$ErrorActionPreference = "Stop"

function Get-VenvPython {
    $venvPython = ".venv\Scripts\python.exe"
    if (Test-Path $venvPython) {
        return $venvPython
    }
    return "python"
}

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    throw "git wurde nicht gefunden."
}

$repoRoot = (& git rev-parse --show-toplevel).Trim()
if (-not $repoRoot) {
    throw "Kein Git-Repository erkannt."
}

Set-Location $repoRoot
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

$now = Get-Date
$date = $now.ToString("yyyy-MM-dd")
$stamp = $now.ToString("yyyy-MM-dd_HHmmss")
$outPath = Join-Path $OutDir "${date}__ops_quick_check_${stamp}.md"

$branch = (& git rev-parse --abbrev-ref HEAD).Trim()
$head = (& git log -1 --oneline).Trim()
$status = (& git status --short | Out-String).Trim()
if ([string]::IsNullOrWhiteSpace($status)) {
    $status = "(sauber)"
}
$stash = (& git stash list | Out-String).Trim()
if ([string]::IsNullOrWhiteSpace($stash)) {
    $stash = "(keine Stashes)"
}

$pythonCmd = Get-VenvPython
$guardianOutput = & $pythonCmd tools\gitguardian_autopilot\guardian.py run-once 2>&1 | Out-String
$guardianExit = $LASTEXITCODE

$lines = @()
$lines += "# OPS Quick Check"
$lines += ""
$lines += "Zeitpunkt: $($now.ToString('yyyy-MM-dd HH:mm:ss'))"
$lines += "Branch: $branch"
$lines += "Head: $head"
$lines += ""
$lines += "## Git Status"
$lines += '```'
$lines += $status
$lines += '```'
$lines += ""
$lines += "## Stash"
$lines += '```'
$lines += $stash
$lines += '```'
$lines += ""
$lines += "## Guardian run-once"
$lines += "Exit Code: $guardianExit"
$lines += '```'
$lines += $guardianOutput.Trim()
$lines += '```'
$lines += ""
$lines += "## Bewertung"
if ($guardianExit -eq 0) {
    $lines += "- Zustand: stabil"
} else {
    $lines += "- Zustand: pruefen (guardian exit != 0)"
}
$lines += "- Naechster Schritt: Bei Abweichungen `scan` und `plan` ausfuehren."

$lines -join "`n" | Set-Content -Path $outPath -Encoding UTF8
Write-Output "Quick-Check-Bericht erstellt: $outPath"

if (-not [string]::IsNullOrWhiteSpace($MirrorDir)) {
    New-Item -ItemType Directory -Force -Path $MirrorDir | Out-Null
    $target = Join-Path $MirrorDir (Split-Path $outPath -Leaf)
    try {
        Copy-Item $outPath $target -Force
        Write-Output "Quick-Check-Bericht gespiegelt: $target"
    } catch {
        Write-Warning "Spiegelung fehlgeschlagen: $target"
    }
}

if ($Strict -and $guardianExit -ne 0) {
    exit $guardianExit
}

exit 0
