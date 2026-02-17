# Live-Run Non-Intrusive Tasks

## Ziel
Arbeiten ausfuehren, waehrend Autopilot laeuft, ohne laufende Jobs zu stoeren.

## Freigegebene Aufgaben (Run-safe)
1. Doku sync (`README.md`, Runbooks, policies, command refs)
2. Snapshot update (`IST_ZUSTAND_CHATGPT.md`, nur redacted)
3. Telegram Bot UX-Texte und `/help` verbessern
4. Unit-Tests schreiben (ohne Runner-Start von Autopilot)
5. Quarantine-Historie auswerten und Prioritaetenliste pflegen
6. Digistore24 Offer/Funnel Copy vorbereiten
7. Docker Desktop + Scheduler Runbook pflegen
8. Backup/Restore One-Pager aktualisieren
9. Telegram Alert-Schwellen in SSOT-Dokumenten scharfstellen
10. Refactor-Branch-Plan vorbereiten (ohne Rebase/Reset)

## Nicht erlaubt waehrend aktiver Runs
- `git reset --hard`, `git checkout --`, destruktive Aktionen
- gleichzeitige mehrfache Starts von `autopilot_master.ps1`
- manuelles Loeschen von aktiven Lock-/Run-Dateien ohne Watchdog

## Empfehlung
Bei aktiven Runs immer zuerst:
1. `pwsh ./tools/autopilot_watchdog.ps1 -Remediate`
2. Nur read/analysis/docs/tests ausfuehren
3. Keine Parallelstarts von `daily` und `batch`
