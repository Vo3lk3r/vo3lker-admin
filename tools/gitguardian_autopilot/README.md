# GitGuardian Autopilot (Lokal)

## Was das Tool macht
- Erkennt lokale Änderungen im Repository.
- Staged nur Dateien innerhalb einer expliziten Allowlist.
- Blockiert Commit/Push bei Secret-Hinweisen, Deny-Glob-Treffern, zu großen Dateien oder Pfaden außerhalb der Allowlist.
- Führt Sicherheits-Gates aus (`pytest`, optional `ruff`, `compileall`).
- Schreibt Audit-Log, Tagesstatus und Tagesreport auf Deutsch.

## Aktivierung des Autopiloten
1. Datei `tools/gitguardian_autopilot/config.yml` öffnen.
2. `autopilot_on: true` setzen.
3. Optional: Intervall, Checks und Limits anpassen.

Wichtig: Standard ist absichtlich `autopilot_on: false`.

## Panic Button
Wenn die Datei `AUTOPILOT_OFF` im Repo-Root existiert, stoppt `run-once` sofort ohne Commit/Push.

## Typische Gründe, warum GitHub "inaktiv" wirkt
- `autopilot_on` ist `false`.
- Datei `AUTOPILOT_OFF` ist vorhanden.
- Secret Scan hat Treffer erkannt.
- Dateien sind außerhalb der Allowlist.
- Denied-Glob hat angeschlagen.
- Tests/Checks sind fehlgeschlagen.
- Lock-Datei verhindert parallelen Lauf.

## Runtime-Drift gezielt isolieren
- Fuer die bekannte Laufzeitdatei `config/sovereign_mesh.json` gibt es ein lokales Hilfsskript:
  - `tools/runtime_drift_guard.ps1 -Mode status`
  - `tools/runtime_drift_guard.ps1 -Mode quarantine`
- `status` prueft nur den Drift-Status.
- `quarantine` stasht ausschliesslich diese Datei (kein globales Stash).

## Automatischer Spiegel (Mirror)
- Optional kann jeder Tagesstatus und Tagesreport automatisch in einen lokalen Spiegelordner kopiert werden.
- Konfiguration in `tools/gitguardian_autopilot/config.yml`:
  - `mirror.enabled: true|false`
  - `mirror.target_dir: "C:\\Users\\volke\\Desktop\\Info für GPT"`
- Bei aktiviertem Mirror schreibt jeder Befehl mit Tagesausgabe (`status`, `scan`, `plan`, `doctor`, `run-once`) die Dateien zusätzlich dorthin.

## Sicherheitsgarantien
- Kein `git add .`
- Kein Force-Push
- Kein Rebase, kein Reset-Hard, kein History-Rewrite
- Re-Scan nach Staging vor Commit
- Detaillierte deutsche Logs unter `logs/gitguardian_autopilot/`

## Schnellstart
```powershell
# Status
powershell -File tools/gitguardian_autopilot/ps/gitguardian.ps1 -Command status

# Sicherheitsprüfung
powershell -File tools/gitguardian_autopilot/ps/gitguardian.ps1 -Command scan

# Ein Lauf
powershell -File tools/gitguardian_autopilot/ps/gitguardian.ps1 -Command run-once

# OPS Quick Check (inkl. optionaler Spiegelung)
powershell -File tools/ops_quick_check.ps1 -MirrorDir "C:\Users\volke\Desktop\Info für GPT"

# OPS Quick Check im Strict-Mode (liefert Fehlercode bei Guardian-Fehlern)
powershell -File tools/ops_quick_check.ps1 -Strict
```

Nächste Schritte: `doctor` ausführen und danach geplante Task installieren.
