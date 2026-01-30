# Backup Checkliste

Diese Checkliste dient der manuellen oder wöchentlichen Überprüfung der Backup-Integrität.

## Tägliche Prüfung (Operator)

- [ ] **Existenz**: Wurde das gestrige Backup erstellt?
- [ ] **Größe**: Ist die Dateigröße plausibel (ähnlich wie Vortag, keine 0 KB)?
- [ ] **Log**: Gibt es Fehlermeldungen im Backup-Job-Log?

## Wöchentliche Prüfung (Admin)

- [ ] **Validierung**: Lässt sich das Archiv öffnen/lesen?
- [ ] **Stichprobe**: Ist eine zufällige Datei aus `01_SYSTEM/cases` im Backup enthalten und lesbar?
- [ ] **Offsite**: Wurde die Kopie an den externen Speicherort (Cloud/Offsite) übertragen?

## Monatlicher Restore Drill

- [ ] **Drill durchführen**: Befolgen Sie `RESTORE_DRILL.md` in einem temporären Verzeichnis.
- [ ] **Zeit messen**: Wurde die RTO (Recovery Time Objective) eingehalten?
- [ ] **Dokumentation**: Aktualisieren Sie `RESTORE_DRILL.md` falls Probleme auftraten.

## Quartalsweise Review

- [ ] **Assets**: Sind neue Verzeichnisse hinzugekommen, die in `CRITICAL_ASSETS.md` fehlen?
- [ ] **Retention**: Werden alte Backups gemäß Policy gelöscht (Speicherplatz-Management)?
- [ ] **Secrets**: Wurden Encryption Keys rotiert?
