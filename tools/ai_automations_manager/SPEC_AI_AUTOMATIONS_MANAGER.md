# SPEC – AI Automations Manager (Vo3lk3r)
Stand: 2026-02-25

## 1) Zweck
Ein "AI Automations Manager" ist die **Steuerzentrale** für wiederkehrende Automationen:
- Repo/Git-Checks
- Reports & Summaries
- Ordner-Watcher (nur Allowlist)
- Pipeline-Schritte (z. B. YouTube-Fabrik: Preflight → Build → QC → Package)

**Nicht**: Er ist kein "Allmacht-Bot". Er arbeitet strikt nach Konfig + Gates.

## 2) Kernprinzipien (Safety by Design)
1. **Autopilot Kill-Switch**
   - Wenn `AUTOPILOT_OFF=1` → keine Actions.
2. **Allowlist**
   - Der Manager darf nur in erlaubten Basispfaden lesen/schreiben.
3. **No Secrets**
   - Config enthält keine Secrets. Secrets nur in `.env.local` (nicht committen).
4. **Idempotenz**
   - Jeder Task kann mehrfach laufen ohne Schaden (z. B. "check", "report", "sync-safe").
5. **Small Steps + Logs**
   - Jeder Run erzeugt Logs + Status-Snapshot.

## 3) Architektur (MVP)
- **Scheduler**: Windows Task Scheduler ruft alle X Minuten auf:
  - `python -m automation_manager.main --once --config ...`
- **State Store**: `state/state.json` (letzte Runs, next_run_at, error_count)
- **Task Types** (safe)
  - `plugin_call`: ruft Python-Plugin-Funktion auf (empfohlen)
  - `shell_command`: optional, standardmäßig blockiert (muss explizit freigeschaltet werden)

## 4) Task Lifecycle
1. load config
2. safety gates
3. compute due tasks
4. run task → capture output
5. write log + update state
6. exit

## 5) Observability (Minimum)
- `logs/manager.log` (append)
- `logs/runs/<task_id>_<timestamp>.log`
- `state/state.json`

## 6) Erweiterungen (später)
- Telegram Notifier (Push bei Fehlern)
- Dashboard-Endpoint /metrics
- "Context Recovery" Auto-Prompt wenn Task mehrfach fehlschlägt
