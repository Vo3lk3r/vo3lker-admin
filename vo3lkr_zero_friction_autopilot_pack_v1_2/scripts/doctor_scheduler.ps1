param(
    [string]$OutFile = "logs\scheduler_doctor_latest.md",
    [switch]$Quiet
)

$ErrorActionPreference = "Stop"

$packRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $packRoot

if (-not (Test-Path "logs")) {
    New-Item -ItemType Directory -Force -Path "logs" | Out-Null
}

function Probe-Schtasks {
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
            Code = 127
            Output = "schtasks.exe nicht gefunden"
            SchtasksPath = ""
            FailureType = "binary_missing"
        }
    }

    $out = & $schtasksPath /Query /FO LIST 2>&1
    $code = $LASTEXITCODE
    $txt = ($out | Out-String).Trim()
    if (-not $txt) { $txt = "-" }

    $failureType = "none"
    if ($code -ne 0) {
        if ($txt -match "Zugriff verweigert|Das System kann den angegebenen Pfad nicht finden|RPC|Taskplaner|Dienst") {
            $failureType = "infra"
        } else {
            $failureType = "query_failed"
        }
    }
    return [pscustomobject]@{
        Code = $code
        Output = $txt
        SchtasksPath = $schtasksPath
        FailureType = $failureType
    }
}

function Probe-ScheduleService {
    try {
        $svc = Get-Service -Name "Schedule" -ErrorAction Stop
        return [pscustomobject]@{
            Ok = $true
            Status = "$($svc.Status)"
            StartType = "$($svc.StartType)"
            Error = ""
        }
    } catch {
        return [pscustomobject]@{
            Ok = $false
            Status = "-"
            StartType = "-"
            Error = $_.Exception.Message
        }
    }
}

function Get-RepairHints {
    param(
        [pscustomobject]$Probe,
        [pscustomobject]$Service,
        [string]$UserName,
        [bool]$IsAdmin
    )

    $hints = @()
    $txt = "$($Probe.Output)"

    if ($Probe.Code -eq 0) {
        $hints += "Keine Reparatur notwendig."
        return $hints
    }

    if (-not $Service.Ok) {
        $hints += "Taskplaner-Dienst ist nicht sauber lesbar. In normaler PowerShell pruefen:"
        $hints += "  Get-Service Schedule"
    } elseif ($Service.Status -ne "Running") {
        $hints += "Taskplaner-Dienst laeuft nicht. Starten (mit passenden Rechten):"
        $hints += "  Start-Service Schedule"
    }

    if ($txt -match "Zugriff verweigert") {
        $hints += "Berechtigungsproblem erkannt."
        $hints += "  PowerShell im Benutzerkontext (nicht eingeschraenkte Session) starten."
        if (-not $IsAdmin) {
            $hints += "  Optional testweise als Administrator ausfuehren."
        }
    }

    if ($txt -match "Das System kann den angegebenen Pfad nicht finden") {
        $hints += "Kontext-/Umgebungsproblem erkannt (Scheduler-Aufruf kann lokalen Kontext nicht aufloesen)."
        $hints += "  Test in normaler PowerShell:"
        $hints += "    schtasks /Query /FO LIST"
        $hints += "  Wenn dort OK: in dieser Session ist der Kontext eingeschraenkt."
    }

    if ($txt -match "RPC-Server" -or $txt -match "RPC") {
        $hints += "RPC-Problem erkannt. Rechner/Taskplaner-Dienst pruefen, dann erneut testen."
    }

    if ($UserName -match "CodexSandboxOffline") {
        $hints += "Hinweis: Sandbox-Benutzer erkannt. Scheduler-Aufrufe koennen dort eingeschraenkt sein."
    }

    if ($hints.Count -eq 0) {
        $hints += "Unbekannter Scheduler-Fehler. Diagnose erweitern:"
        $hints += "  schtasks /Query /FO LIST"
        $hints += "  Get-Service Schedule"
    }

    return $hints
}

$who = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).
    IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
$probe = Probe-Schtasks
$svc = Probe-ScheduleService
$hints = Get-RepairHints -Probe $probe -Service $svc -UserName $who -IsAdmin $isAdmin

$health = if ($probe.Code -eq 0) { "OK" } else { "FEHLER" }

$lines = @()
$lines += "# Scheduler Doctor (v1.2)"
$lines += ""
$lines += "Zeit: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
$lines += "Benutzer: $who"
$lines += "Admin: $isAdmin"
$lines += "Schtasks-Pfad: $($(if ($probe.SchtasksPath) { $probe.SchtasksPath } else { "nicht gefunden" }))"
$lines += "Schtasks Probe: $health (ExitCode=$($probe.Code))"
$lines += "Fehlertyp: $($probe.FailureType)"
$lines += "Dienst 'Schedule': Status=$($svc.Status), StartType=$($svc.StartType)"
if (-not $svc.Ok) {
    $lines += "Dienstfehler: $($svc.Error)"
}
$lines += ""
$lines += "## Schtasks Ausgabe (gekuerzt)"
$preview = $probe.Output
if ($preview.Length -gt 1200) {
    $preview = $preview.Substring(0, 1200) + "...(gekuerzt)"
}
$lines += '```text'
$lines += $preview
$lines += '```'
$lines += ""
$lines += "## Bewertung"
if ($probe.Code -eq 0) {
    $lines += "- Scheduler-Zugriff: OK"
    $lines += "- Empfehlung: Normalbetrieb"
    $exitCode = 0
} else {
    $lines += "- Scheduler-Zugriff: FEHLER"
    $lines += "- Empfehlung: Konkrete Schritte unten ausfuehren und danach erneut testen"
    $exitCode = 1
}
$lines += ""
$lines += "## Konkrete Schritte"
foreach ($h in $hints) {
    $lines += "- $h"
}

$lines -join [Environment]::NewLine | Set-Content -Encoding UTF8 -Path $OutFile
if (-not $Quiet) {
    Write-Host "Scheduler-Doctor geschrieben: $OutFile"
}
exit $exitCode
