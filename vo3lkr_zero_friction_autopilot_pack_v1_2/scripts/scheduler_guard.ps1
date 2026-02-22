function Test-SchedulerAccessible {
    $schtasksPath = $null
    try {
        $cmd = Get-Command schtasks.exe -ErrorAction Stop
        $schtasksPath = $cmd.Source
    } catch {
        $fallback = Join-Path $env:WINDIR "System32\schtasks.exe"
        if (Test-Path $fallback) {
            $schtasksPath = $fallback
        }
    }

    if (-not $schtasksPath) {
        return [pscustomobject]@{
            IsAccessible = $false
            Reason = "schtasks.exe nicht gefunden"
        }
    }

    $probe = & $schtasksPath /Query /FO LIST 2>&1
    $code = $LASTEXITCODE
    $text = ($probe | Out-String).Trim()

    if ($code -eq 0) {
        return [pscustomobject]@{
            IsAccessible = $true
            Reason = ""
        }
    }

    if (-not $text) {
        $text = "Unbekannter Fehler bei schtasks /Query ($schtasksPath)"
    }

    return [pscustomobject]@{
        IsAccessible = $false
        Reason = $text
    }
}

function Assert-SchedulerAccessible {
    param(
        [string]$Operation = "Scheduler-Operation"
    )

    $health = Test-SchedulerAccessible
    if ($health.IsAccessible) {
        return $true
    }

    Write-Host ""
    Write-Host "ABBRUCH: $Operation nicht moeglich, Scheduler lokal nicht verfuegbar."
    Write-Host "Grund: $($health.Reason)"
    Write-Host "Hinweis: PowerShell im Benutzerkontext starten und Taskplaner-Dienst pruefen."
    return $false
}
