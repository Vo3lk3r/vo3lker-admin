# Workspace Drift Report (v1.2)
_Stand: 2026-02-22_

## Kurzbefund
- Pfad: `vo3lkr_zero_friction_autopilot_pack_v1_2/`
- Gesamtdateien: `224`
- Hauptquelle fuer Drift: `logs/` mit vielen Laufartefakten und Snapshot-Ketten.

## Klassifizierung
- `harmlos`:
  - `agents/`, `checklists/`, `codex/`, `config/`, `docs/`, `runbooks/`, `scripts/`, `tools/`
- `review-required`:
  - `governance/decision_queue.jsonl` (laufzeitnah, aktuell leer)
  - `MANIFEST_SHA256.json` (sollte nach finalem Inhalt ggf. neu erzeugt werden)
- `blocking`:
  - `logs/**` (laufende Zustandsdateien, Snapshots, Runtime-Reports)

## Umgesetzte Stabilisierung
- Lokale Exclude-Sperre fuer `vo3lkr_zero_friction_autopilot_pack_v1_2/` entfernt (damit Inhalte wieder sichtbar/versionierbar sind).
- Neue Datei `vo3lkr_zero_friction_autopilot_pack_v1_2/.gitignore`:
  - ignoriert `logs/**` und lokale Runtime-Artefakte.
- `tools/make_snapshot.py` gehaertet:
  - verhindert rekursives Snapshot-Wachstum bei `logs/`.
  - ignoriert Unterordner am `logs`-Root beim Snapshot-Kopieren.
  - ignoriert lokale Cache-/Temp-Muster (`__pycache__`, `*.pyc`, `*.tmp`, `*.bak`).
- Tooling repariert:
  - `tools/decision_bundler.py` Syntaxfehler beseitigt.
  - `tools/secret_scan_stub.py` Regex-/String-Syntaxfehler beseitigt.

## Verifikation
- Secret-Pattern-Scan im Pack: **kein Treffer**.
- Snapshot-Test erfolgreich:
  - `python tools/make_snapshot.py ... --out logs/snapshots` laeuft ohne Rekursionsfehler.
  - Im Snapshot unter `.../logs` liegen nur Dateien, keine rekursiven Unterordner.
- `python -m compileall tools -q`: **OK**.

## Empfohlener erster Commit-Umfang
- `vo3lkr_zero_friction_autopilot_pack_v1_2/.gitignore`
- `vo3lkr_zero_friction_autopilot_pack_v1_2/tools/make_snapshot.py`
- `vo3lkr_zero_friction_autopilot_pack_v1_2/tools/decision_bundler.py`
- `vo3lkr_zero_friction_autopilot_pack_v1_2/tools/secret_scan_stub.py`
- `vo3lkr_zero_friction_autopilot_pack_v1_2/scripts/check_all_tasks.ps1`
- `vo3lkr_zero_friction_autopilot_pack_v1_2/scripts/doctor_scheduler.ps1`
- `vo3lkr_zero_friction_autopilot_pack_v1_2/scripts/scheduler_guard.ps1`
- `vo3lkr_zero_friction_autopilot_pack_v1_2/docs/WORKSPACE_DRIFT_REPORT_DE.md`

## Nächste Schritte
1. Nur den sicheren Kern (oben) stagen.
2. Danach gesondert entscheiden, ob komplette Pack-Inhalte versioniert werden sollen.
3. `MANIFEST_SHA256.json` erst nach finaler Datei-Auswahl aktualisieren.
