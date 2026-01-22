# Backup Richtlinie (Policy)

## 1. Zielsetzung
Sicherstellung der Geschäftskontinuität durch Schutz kritischer Assets vor Datenverlust durch Hardwarefehler, menschliches Versagen oder Cyber-Vorfälle.

## 2. Strategie: 3-2-1 Regel
*   **3** Kopien der Daten (1x Produktion, 2x Backup)
*   **2** verschiedene Medien (z.B. Lokale SSD, NAS/Cloud)
*   **1** Kopie extern (Offsite/Cloud)

## 3. Backup-Zeitplan

| Typ | Frequenz | Ziel | Retention (Aufbewahrung) | Inhalt |
|-----|----------|------|--------------------------|--------|
| **Snapshot** | Stündlich | Lokal (`./backup/hourly`) | 24 Stunden | `01_SYSTEM/registers/`, `01_SYSTEM/cases/` |
| **Daily** | Täglich (23:00) | Externes LW / NAS | 30 Tage | Alles in `CRITICAL_ASSETS.md` (Level 1 & 2) |
| **Weekly** | Wöchentlich (So) | Cloud / Offsite | 1 Jahr | Vollständiges Archiv inkl. `.env` (verschlüsselt) |

## 4. Verantwortlichkeiten

*   **Backup Operator (VO3LK3R)**:
    *   Überwachung der täglichen Backups.
    *   Behebung von Fehlern im Backup-Prozess.
*   **System Administrator**:
    *   Bereitstellung der Speicherinfrastruktur.
    *   Verwaltung der Encryption Keys.

## 5. Verschlüsselung & Sicherheit
*   Alle Backups, die `01_SYSTEM` oder `.env` enthalten, **MÜSSEN** verschlüsselt werden (z.B. AES-256).
*   Passwörter/Keys für die Entschlüsselung dürfen **NICHT** im Backup selbst gespeichert werden.
*   Backup-Ziele sollten für normale User nur "Append-Only" oder "Read-Only" zugreifbar sein (Ransomware-Schutz).

## 6. Namenskonvention
Backup-Archive folgen dem Schema:
`VO3LKR_BACKUP_<TYPE>_<YYYYMMDD_HHMMSS>.zip`

Beispiel:
`VO3LKR_BACKUP_DAILY_20251220_230000.zip`

## 7. Prozess für manuelle Sicherung (Interim)

Bis zur vollständigen Automatisierung gilt folgender manueller Prozess:

1.  PowerShell Terminal öffnen.
2.  Backup-Skript ausführen:
    ```powershell
    # Tägliches Backup (Standard)
    .\backup.ps1 -Type Daily

    # Manuelles Offsite-Backup (Wöchentlich)
    .\backup.ps1 -Type Weekly -TargetDir "X:\Backups"
    ```
3.  Erfolg prüfen (Grönes "Backup-Vorgang abgeschlossen" im Log).

## 8. Automatisierung

Das Skript `backup.ps1` kann als Geplanter Task (Task Scheduler) eingerichtet werden:
*   Trigger: Täglich 23:00 Uhr
*   Action: `pwsh.exe -File C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check\backup.ps1 -Type Daily`
