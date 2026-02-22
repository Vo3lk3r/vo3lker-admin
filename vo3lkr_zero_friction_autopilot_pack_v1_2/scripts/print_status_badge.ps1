param(
    [string]$StatusFile = "logs\overall_status.txt"
)

$ErrorActionPreference = "Stop"

$packRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $packRoot

$status = if (Test-Path $StatusFile) {
    (Get-Content -Raw $StatusFile).Trim().ToUpperInvariant()
} else {
    "UNKNOWN"
}

$stamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

switch ($status) {
    "GRUEN" {
        Write-Output "[STATUS] $stamp | GRUEN | Betrieb stabil"
        exit 0
    }
    "GELB" {
        Write-Output "[STATUS] $stamp | GELB | Warnung: mind. ein Task fehlerhaft"
        exit 1
    }
    "ROT" {
        Write-Output "[STATUS] $stamp | ROT | Kritisch: mind. ein Task fehlt"
        exit 2
    }
    default {
        Write-Output "[STATUS] $stamp | UNKNOWN | Keine valide Statusquelle"
        exit 3
    }
}
