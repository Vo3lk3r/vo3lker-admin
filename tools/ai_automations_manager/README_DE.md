# Vo3lk3r – AI Automations Manager (Pack)
Stand: 2026-02-25

## Was ist das?
Ein **lokaler** Automations-Manager, der wiederkehrende Jobs sicher ausführt (Checks, Reports, Sync, Content-Pipeline-Schritte)
und **Status/Logs** schreibt – ohne dass du ständig manuell eingreifen musst.

## Ziel (MVP)
- Tasks sind **YAML-konfiguriert**
- Ausführung ist **idempotent** (kein Chaos bei Wiederholung)
- **Safety-Gates**: Autopilot-Aus-Schalter, Allowlist, keine Secrets
- Läuft per **Windows Task Scheduler** (jede Minute / alle 5 Min)

## Quickstart (lokal)
1. Ordner ins Repo kopieren: `tools/ai_automations_manager/`
2. venv aktivieren und deps installieren:
   - `pip install -r requirements.txt`
3. Config anpassen: `config/automations.yaml`
4. Einmal testen:
   - `python -m automation_manager.main --once --config config/automations.yaml`
5. Task Scheduler einrichten (siehe Runbook).

## Wichtige Schalter
- `AUTOPILOT_OFF=1` → Manager macht **nichts**, schreibt nur Log.
- `ALLOWLIST_BASES` → nur diese Ordner dürfen gelesen werden.
- `.env.local` → nur lokal, nie committen.

## Dateien
- `SPEC_AI_AUTOMATIONS_MANAGER.md` → vollständige Spezifikation
- `config/automations.yaml` → Beispiel-Config
- `runbooks/` → Setup + Safety
- `src/automation_manager/` → minimaler Manager (Python)
