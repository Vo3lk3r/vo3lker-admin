param(
    [Parameter(Mandatory = $true)]
    [string]$PathToCheck,
    [string]$ExpectedSha256 = "",
    [switch]$EmitMarkerFile
)

$ErrorActionPreference = "Stop"

function Get-Sha256([string]$p) {
    return (Get-FileHash -Path $p -Algorithm SHA256).Hash.ToLowerInvariant()
}

$root = Split-Path -Parent $PSScriptRoot
$resolved = if ([System.IO.Path]::IsPathRooted($PathToCheck)) { $PathToCheck } else { Join-Path $root $PathToCheck }
$stamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss zzz"

if (-not (Test-Path $resolved)) {
    throw "PREWRITE_GUARD_FAIL: missing file: $resolved"
}

$hash = Get-Sha256 $resolved

if ($ExpectedSha256 -and ($hash -ne $ExpectedSha256.ToLowerInvariant())) {
    throw "PREWRITE_GUARD_FAIL: hash mismatch for $resolved (actual=$hash expected=$ExpectedSha256)"
}

$line = "PREWRITE_GUARD_OK | $stamp | path=$resolved | sha256=$hash"
Write-Host $line

if ($EmitMarkerFile) {
    $markerDir = Join-Path $root "logs"
    if (-not (Test-Path $markerDir)) {
        New-Item -ItemType Directory -Path $markerDir | Out-Null
    }
    $marker = Join-Path $markerDir "prewrite_guard_last.txt"
    Set-Content -Path $marker -Value $line -Encoding UTF8
}
