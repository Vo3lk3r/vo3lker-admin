# Wiederherstellungsplan (Restore Drill)

## 🎯 Szenario: Vollständiger Datenverlust (Total Loss)
**Annahme**: Das Projektverzeichnis wurde gelöscht oder korrumpiert. Ein Backup-Archiv ist verfügbar.

## 1. Vorbereitung (Clean Room)
1.  Stellen Sie sicher, dass eine saubere Umgebung bereitsteht (Python, PowerShell installiert).
2.  Lokalisieren Sie das letzte valide Backup-Archiv (z.B. `VO3LKR_BACKUP_DAILY_20251220.zip`).
3.  Halten Sie den Entschlüsselungs-Key bereit (falls verschlüsselt).

## 2. Wiederherstellungsschritte

### Schritt A: Basis wiederherstellen
1.  Erstellen Sie das Projektverzeichnis neu:
    ```powershell
    New-Item -ItemType Directory -Path "c:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check-RESTORED"
    ```
2.  Entpacken Sie das Backup in dieses Verzeichnis:
    ```powershell
    Expand-Archive -Path "X:\Backups\VO3LKR_BACKUP_DAILY_....zip" -DestinationPath "c:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check-RESTORED"
    ```

### Schritt B: Umgebung reaktivieren
1.  Navigieren Sie in das Verzeichnis.
2.  Prüfen Sie, ob `.env` vorhanden ist. Falls nicht, stellen Sie es aus dem sicheren Secrets-Store wieder her.
3.  Erstellen Sie das Virtual Environment neu (da es ausgeschlossen wurde):
    ```powershell
    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -r src/requirements.txt (oder äquivalent)
    ```

### Schritt C: Integritätsprüfung (Smoke Test)
1.  Prüfen Sie die Dateistruktur:
    ```powershell
    Test-Path "01_SYSTEM/registers/legal_cases.csv"
    ```
2.  Führen Sie den `doctor` Check aus (falls vorhanden) oder einen einfachen Smoke-Test:
    ```powershell
    python -m src.setup_check
    ```

## 3. Verifikation (Success Criteria)
Der Restore gilt als erfolgreich, wenn:
*   [ ] Alle Dateien aus `CRITICAL_ASSETS.md` vorhanden sind.
*   [ ] Die Anwendung startet ohne Konfigurationsfehler.
*   [ ] Ein Test-Lesezugriff auf `legal_cases.csv` erfolgreich ist.

## 4. Rollback
Sollte der Restore fehlschlagen:
1.  Löschen Sie das `-RESTORED` Verzeichnis.
2.  Analysieren Sie das Backup-Log.
3.  Versuchen Sie das nächst-ältere Backup.
