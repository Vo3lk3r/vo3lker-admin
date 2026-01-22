<#
.SYNOPSIS
    Automatisches Backup-Skript für VO3LKR Critical Assets.

.DESCRIPTION
    Erstellt ein Backup der in CRITICAL_ASSETS.md definierten Bereiche.
    Unterstützt Retention-Management (Löschen alter Backups).

    ACHTUNG: Standardmäßig wird Windows Compress-Archive genutzt (keine Verschlüsselung).
    Für Produktionsdaten sollte das Zielverzeichnis auf einem BitLocker-verschlüsselten Laufwerk liegen
    oder 7-Zip integriert werden.

.PARAMETER TargetDir
    Das Zielverzeichnis für die Backups. Default: ".\backups"

.PARAMETER Type
    Der Backup-Typ (Hourly, Daily, Weekly). Beeinflusst Benennung und Retention.
    Default: "Daily"

.PARAMETER RetentionCount
    Anzahl der Backups, die behalten werden sollen. Ältere werden gelöscht.
    Default: 7

.EXAMPLE
    .\backup.ps1 -Type Daily
    Erstellt ein tägliches Backup im Standardordner.

.EXAMPLE
    .\backup.ps1 -TargetDir "X:\Backups" -Type Weekly -RetentionCount 4
#>

param(
    [string]$TargetDir = ".\backups",
    [ValidateSet("Hourly", "Daily", "Weekly")]
    [string]$Type = "Daily",
    [int]$RetentionCount = 7
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

# --- Konfiguration ---
$SourceDirs = @(
    "01_SYSTEM",
    "src",
    "docs",
    ".env" # Kritisch!
)

# Exclusions für Compress-Archive (limitiert, daher filtern wir vorher)
$ExcludePatterns = @(
    "__pycache__",
    "*.pyc",
    ".venv",
    "node_modules",
    "output",
    "eval_results",
    "*.tmp",
    ".git" # Git ist meist zu groß/komplex für einfaches Zip, Repo sollte separat gesynct werden.
    # Wenn .git gewünscht ist, Zeile entfernen. Hier exkludiert laut CRITICAL_ASSETS.md (Code recoverable).
)

# --- Init ---
$Timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$BackupName = "VO3LKR_BACKUP_${Type}_${Timestamp}"
$ZipPath = Join-Path $TargetDir "$BackupName.zip"
$LogPath = Join-Path $TargetDir "backup_log.txt"

# Zielverzeichnis erstellen
if (-not (Test-Path $TargetDir)) {
    New-Item -ItemType Directory -Path $TargetDir | Out-Null
    Write-Host "Verzeichnis erstellt: $TargetDir" -ForegroundColor Cyan
}

# Logging Funktion
function Log-Message([string]$Msg, [string]$Level = "INFO") {
    $LogEntry = "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] [$Level] $Msg"
    Write-Host $LogEntry -ForegroundColor ($Level -eq "ERROR" ? "Red" : "Green")
    Add-Content -Path $LogPath -Value $LogEntry
}

try {
    Log-Message "Starte Backup ($Type)..."

    # 1. Temporäres Staging-Verzeichnis für sauberes Zippen
    $TempDir = Join-Path $env:TEMP "VO3LKR_BACKUP_STAGING_$Timestamp"
    New-Item -ItemType Directory -Path $TempDir | Out-Null

    Log-Message "Staging nach: $TempDir"

    foreach ($Item in $SourceDirs) {
        if (Test-Path $Item) {
            $Dest = Join-Path $TempDir $Item
            if (Test-Path -Path $Item -PathType Container) {
                # Verzeichnis kopieren mit Robocopy (Robust & Schnell)
                Log-Message "Sichere Verzeichnis: $Item"

                # Zielverzeichnis explizit angeben (Robocopy spiegelt Inhalt)
                if (-not (Test-Path $Dest)) { New-Item -ItemType Directory -Path $Dest | Out-Null }

                # Robocopy Args: /E (Rekursiv), /XJ (Keine Junctions), /R:1 (Retry), /NFL (No Log)
                # Excludes direkt hier für Performance
                $RoboArgs = @($Item, $Dest, "/E", "/XJ", "/R:1", "/W:1", "/NFL", "/NDL", "/XD", ".venv", "node_modules", "__pycache__", ".git", "output", "eval_results")

                # Start Robocopy via Start-Process um ExitCode sauber zu fangen
                $Proc = Start-Process robocopy -ArgumentList $RoboArgs -NoNewWindow -Wait -PassThru

                # Robocopy Exit Codes: 0-7 = Success/Partial Success
                if ($Proc.ExitCode -gt 7) {
                    Log-Message "WARNUNG: Robocopy Fehler bei $Item (Code $($Proc.ExitCode))" "WARN"
                }
            }
            else {
                # Datei kopieren
                Log-Message "Kopiere Datei: $Item"
                $Parent = Split-Path $Item -Parent
                if ([string]::IsNullOrEmpty($Parent)) { $Parent = "." }
                $File = Split-Path $Item -Leaf

                # Robocopy für einzelne Datei
                $RoboArgs = @($Parent, $TempDir, $File, "/R:1", "/W:1", "/NFL", "/NDL")
                $Proc = Start-Process robocopy -ArgumentList $RoboArgs -NoNewWindow -Wait -PassThru
                if ($Proc.ExitCode -gt 7) {
                    Log-Message "WARNUNG: Robocopy Fehler bei $Item (Code $($Proc.ExitCode))" "WARN"
                }
            }
        }
        else {
            Log-Message "WARNUNG: Quelle nicht gefunden: $Item" "WARN"
        }
    }

    # 2. Bereinigen (Fein-Granulare Exclusions)
    Log-Message "Bereinige Exclusions..."
    foreach ($Excl in $ExcludePatterns) {
        Get-ChildItem -Path $TempDir -Recurse -Force -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -like $Excl } |
        Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
    }

    # 3. Komprimieren
    Log-Message "Erstelle Archiv: $ZipPath"
    Compress-Archive -Path "$TempDir\*" -DestinationPath $ZipPath -CompressionLevel Optimal

    # 4. Verifizieren
    if (Test-Path $ZipPath) {
        $Size = (Get-Item $ZipPath).Length / 1MB
        Log-Message "Backup erfolgreich erstellt. Größe: $([math]::Round($Size, 2)) MB"
    }
    else {
        throw "Zip-Datei wurde nicht erstellt!"
    }

    # 5. Aufräumen (Staging)
    Remove-Item -Path $TempDir -Recurse -Force
    Log-Message "Staging bereinigt."

    # 6. Retention Policy anwenden
    Log-Message "Prüfe Retention (Max: $RetentionCount)..."
    $OldBackups = Get-ChildItem -Path $TargetDir -Filter "VO3LKR_BACKUP_${Type}_*.zip" | Sort-Object CreationTime
    if ($OldBackups.Count -gt $RetentionCount) {
        $ToDelete = $OldBackups[0..($OldBackups.Count - $RetentionCount - 1)]
        foreach ($File in $ToDelete) {
            Log-Message "Lösche altes Backup: $($File.Name)"
            Remove-Item $File.FullName -Force
        }
    }

    Log-Message "Backup-Vorgang abgeschlossen."

}
catch {
    Log-Message "FEHLER beim Backup: $_" "ERROR"
    exit 1
}
