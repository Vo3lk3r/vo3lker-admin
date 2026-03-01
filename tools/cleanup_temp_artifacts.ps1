param(
    [ValidateSet("status", "cleanup")]
    [string]$Mode = "cleanup",
    [switch]$WriteLocalExclude
)

$ErrorActionPreference = "Stop"

function Get-RepoRoot {
    $root = (& git rev-parse --show-toplevel 2>$null).Trim()
    if (-not $root) {
        throw "Kein Git-Repository erkannt."
    }
    return $root
}

function Get-TempDirectories {
    param([string]$Root)

    $patterns = @(
        ".pytest_tmp*",
        ".tmp_pytest_*",
        "pytest_tmp*",
        "tmp_pytest*",
        "tmp*"
    )

    $seen = @{}
    $results = @()
    foreach ($pattern in $patterns) {
        $dirs = Get-ChildItem -Path $Root -Directory -Force -Filter $pattern -ErrorAction SilentlyContinue
        foreach ($d in $dirs) {
            if (-not $seen.ContainsKey($d.FullName)) {
                $seen[$d.FullName] = $true
                $results += $d
            }
        }
    }
    return $results
}

function Update-LocalExclude {
    param([string]$RepoRoot)

    $excludeFile = Join-Path $RepoRoot ".git/info/exclude"
    $patterns = @(
        ".pytest_tmp*",
        ".tmp_pytest_*/",
        "pytest_tmp*/",
        "tmp_pytest*/"
    )

    $existing = @()
    if (Test-Path -LiteralPath $excludeFile) {
        $existing = Get-Content -LiteralPath $excludeFile -ErrorAction SilentlyContinue
    }

    $added = 0
    foreach ($p in $patterns) {
        if (-not ($existing -contains $p)) {
            Add-Content -LiteralPath $excludeFile -Value $p
            $added++
        }
    }
    return $added
}

$repoRoot = Get-RepoRoot
Set-Location $repoRoot

$dirs = Get-TempDirectories -Root $repoRoot
if (-not $dirs -or $dirs.Count -eq 0) {
    Write-Output "[cleanup_temp_artifacts] Keine Temp-Verzeichnisse gefunden."
    if ($WriteLocalExclude) {
        try {
            $added = Update-LocalExclude -RepoRoot $repoRoot
            Write-Output "[cleanup_temp_artifacts] .git/info/exclude aktualisiert (+$added)."
        }
        catch {
            Write-Warning "[cleanup_temp_artifacts] .git/info/exclude konnte nicht aktualisiert werden: $($_.Exception.Message)"
        }
    }
    exit 0
}

Write-Output "[cleanup_temp_artifacts] Gefundene Temp-Verzeichnisse: $($dirs.Count)"
foreach ($d in $dirs) {
    Write-Output " - $($d.Name)"
}

if ($Mode -eq "status") {
    exit 0
}

$removed = 0
$failed = @()
foreach ($d in $dirs) {
    try {
        Remove-Item -LiteralPath $d.FullName -Recurse -Force -ErrorAction Stop
        $removed++
    }
    catch {
        $failed += "$($d.FullName) :: $($_.Exception.Message)"
    }
}

if ($WriteLocalExclude) {
    try {
        $added = Update-LocalExclude -RepoRoot $repoRoot
        Write-Output "[cleanup_temp_artifacts] .git/info/exclude aktualisiert (+$added)."
    }
    catch {
        Write-Warning "[cleanup_temp_artifacts] .git/info/exclude konnte nicht aktualisiert werden: $($_.Exception.Message)"
    }
}

Write-Output "[cleanup_temp_artifacts] Entfernt: $removed"
if ($failed.Count -gt 0) {
    Write-Warning "[cleanup_temp_artifacts] Fehler beim Entfernen: $($failed.Count)"
    foreach ($f in $failed) {
        Write-Warning " - $f"
    }
    exit 2
}

Write-Output "[cleanup_temp_artifacts] Cleanup abgeschlossen."
exit 0
