param(
    [string]$OutDir = "docs/audit"
)

$ErrorActionPreference = "Stop"

function Get-StashFingerprint {
    param([string[]]$Files)
    if (-not $Files -or $Files.Count -eq 0) {
        return "empty"
    }
    $joined = ($Files -join "`n")
    $sha = [System.Security.Cryptography.SHA256]::Create()
    $bytes = [System.Text.Encoding]::UTF8.GetBytes($joined)
    $hashBytes = $sha.ComputeHash($bytes)
    return [System.BitConverter]::ToString($hashBytes).Replace("-", "").ToLowerInvariant()
}

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    throw "git wurde nicht gefunden."
}

$repoRoot = (& git rev-parse --show-toplevel).Trim()
if (-not $repoRoot) {
    throw "Kein Git-Repository erkannt."
}

Set-Location $repoRoot

$stashes = & git stash list
$rows = @()
foreach ($s in $stashes) {
    $id = ($s -split ":")[0]
    $files = (& git stash show --name-only $id) | Where-Object { $_ -and $_.Trim().Length -gt 0 }
    $rows += [pscustomobject]@{
        Stash       = $id
        Message     = $s
        Count       = $files.Count
        Fingerprint = (Get-StashFingerprint -Files $files)
    }
}

$duplicateGroups = $rows | Group-Object Fingerprint | Where-Object { $_.Count -gt 1 -and $_.Name -ne "empty" }
$timestamp = Get-Date
$date = $timestamp.ToString("yyyy-MM-dd")
$stamp = $timestamp.ToString("yyyy-MM-dd_HHmmss")

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$outPath = Join-Path $OutDir "${date}__stash_cleanup_dryrun_${stamp}.md"

$lines = @()
$lines += "# Stash Cleanup Dry-Run"
$lines += ""
$lines += "Zeitpunkt: $($timestamp.ToString("yyyy-MM-dd HH:mm:ss"))"
$lines += ""
$lines += "## Inventar"
if ($rows.Count -eq 0) {
    $lines += "- Keine Stashes vorhanden."
} else {
    foreach ($r in ($rows | Sort-Object Count -Descending)) {
        $lines += "- $($r.Stash): Dateien=$($r.Count), Fingerprint=$($r.Fingerprint)"
    }
}
$lines += ""
$lines += "## Duplikat-Kandidaten"
if ($duplicateGroups.Count -eq 0) {
    $lines += "- Keine Duplikate erkannt."
} else {
    foreach ($g in $duplicateGroups) {
        $ids = ($g.Group | ForEach-Object { $_.Stash }) -join ", "
        $lines += "- Fingerprint `$($g.Name)`: $ids"
    }
}
$lines += ""
$lines += "## Empfohlene Reihenfolge (nur nach Freigabe)"
$lines += "1. Verifikation mit `git stash show --name-only <stash>`."
$lines += "2. Leere Stashes zuerst entfernen (`fingerprint=empty`)."
$lines += "3. Danach pro Duplikatgruppe genau einen Stash behalten."
$lines += "4. Abschlusskontrolle mit `git stash list`."
$lines += ""
$lines += "## Sicherheit"
$lines += "- In diesem Lauf wurde **kein** `git stash drop` ausgeführt."

$lines -join "`n" | Set-Content -Path $outPath -Encoding UTF8
Write-Output "Dry-Run-Bericht erstellt: $outPath"
