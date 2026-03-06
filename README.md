# VO3LK3R AI Operating System

Diese Repository-Version enthaelt die produktive Autopilot-Erweiterung mit System-Mapping, Task-Generierung, Self-Repair und Cluster-Basisbetrieb innerhalb der Sandbox `C:\Users\volke\Vo3lk3r`.

## Dokumentation

- Docs Index: `docs/INDEX.md`
- Validation Plan: `docs/VALIDATION_PLAN.md`
  Execution-oriented validation checklist for dashboard, healthcheck, guard, command bus, and observability.
- Workspace-Map: `docs/WORKSPACE_MAP.md`
  Operator-facing folder, script, runner, and agent map.
- Workspace-Map JSON: `docs/workspace_map.json`

## Operator Notes

- Fuer das Hauptskript-Kontrollmenue `.\run_control_menu.ps1` verwenden.
- Bei restriktiver Execution Policy fuer das Hauptskript-Kontrollmenue `.\run_control_menu.cmd` verwenden.
- Fuer den kombinierten Grundaufbau `.\run_dev_agent_bootstrap.ps1` verwenden.
- Fuer den kompletten Standardlauf `.\run_dev_agent.ps1` verwenden.
- Bei restriktiver Execution Policy fuer den kompletten Standardlauf `.\run_dev_agent.cmd` verwenden.
- Fuer die sichere Commit-Vorbereitung `.\run_dev_agent_commit_prep.ps1` verwenden.
- Fuer einen konkreten Branch- und Commit-Vorschlag `.\run_dev_agent_commit_plan.ps1` verwenden.
- Fuer ein sicheres `git add`-Vorschlagsskript `.\run_dev_agent_stage_plan.ps1` verwenden.
- Fuer echtes Staging der freigegebenen Dateien `.\run_dev_agent_stage_apply.ps1` verwenden.
- Fuer einen kompakten Release-Vorbereitungsreport `.\run_dev_agent_release_prep.ps1` verwenden.
- Fuer einen vorbereiteten Push-Plan ohne Netzwerknutzung `.\run_dev_agent_push_plan.ps1` verwenden.
- Fuer die kanonische Betriebsfreigabe mit Manifest-, Dashboard-, Healthcheck-, Guard-, Self-Test- und Observability-Pruefung `.\run_dev_agent_release_gate.ps1` verwenden.
- Fuer denselben Freigabe-Lauf mit sauberem Dashboard-Stop am Ende `.\run_dev_agent_release_gate.ps1 -StopDashboardAfterCheck` verwenden.
- Bei restriktiver Execution Policy fuer die Betriebsfreigabe `.\run_dev_agent_release_gate.cmd` verwenden.
- Fuer die GitHub-PR-Vorbereitung im Read-only-Modus `.\run_github_pr_prep.ps1` verwenden.
- Fuer eine Draft-PR-Erstellung nur explizit `.\run_github_pr_prep.ps1 -CreateDraftPr` verwenden.
- Fuer das sichere Laden von `GITHUB_TOKEN`, `OPENAI_API_KEY`, `TELEGRAM_BOT_TOKEN` und `TELEGRAM_CHAT_ID` in die aktuelle Session `.\run_load_secret_env.ps1` verwenden.
- Bei restriktiver Execution Policy fuer das sichere Laden `.\run_load_secret_env.cmd` verwenden.
- Fuer den echten API-Key-Funktionstest `.\run_key_health.ps1` verwenden.
- Bei restriktiver Execution Policy fuer den API-Key-Funktionstest `.\run_key_health.cmd` verwenden.
- Fuer einen sicheren Recovery-Lauf bei Verify-Auffaelligkeiten `.\run_dev_agent_recover.ps1` verwenden.
- Fuer die Manifest-Pruefung des Control Centers `.\run_control_center_manifest.ps1` verwenden.
- Fuer den taeglichen Workspace-Lauf mit Report-Ablage `.\run_dev_agent_daily.ps1` verwenden.
- Fuer den aktuellen Aufbauzustand `.\run_dev_agent_status.ps1` verwenden.
- Fuer den Foundation-Verify-Lauf `.\run_dev_agent_verify.ps1` verwenden.
- Die letzte Freigabeentscheidung liegt unter `01_CORE\dev_agent\data\release_gate_latest.json` sowie `release_gate_report.md`.
- Der letzte GitHub-PR-Prep-Status liegt unter `01_CORE\dev_agent\data\github_pr_latest.json` sowie `github_pr_report.md`.
- Fuer das deutsche Terminal-Menue auf Root-Ebene `.\run_vo3lkr_menu.ps1` verwenden.
- Bei restriktiver Execution Policy stattdessen `.\run_vo3lkr_menu.cmd` verwenden.
- For workspace health checks on Windows hosts with restrictive execution policy, prefer `.\run_healthcheck_hardened.cmd`.
- For command bus operations on the same host class, prefer `.\run_command_bus.cmd` and `.\run_command_bus_hygiene.cmd`.
- For Control Matrix telemetry on the same host class, prefer `.\run_control_matrix_telemetry.cmd` or `.\run_control_matrix_telemetry.ps1`.
- The healthcheck now falls back to native Windows APIs when CIM access is blocked, so disk, memory, uptime, and schema validation still complete without degrading the run unless a real check fails.
- `git_uncommitted` remains an intentional warning. It reflects real repo state and is not auto-suppressed or auto-fixed by the healthcheck.
- The monitoring dashboard now uses an isolated Control-Center runtime under `01_CORE\monitoring\.runtime\control_center\` and records lifecycle/PID diagnostics in `01_CORE\monitoring\logs\control_center_runtime.log`.
- In Codex CLI or similar job-scoped shells, a dashboard process may still be terminated externally after `app_startup`; treat a normal verification run outside that shell as the authoritative persistence check.
- Der Key-Health-Check gegen die geschuetzte `.env` wurde am 2026-03-06 erfolgreich bestaetigt: GitHub `200`, OpenAI `200`, Telegram `200`.
- Das Monitoring-Control-Center zeigt den aktuellen Key-Health-Status jetzt direkt in `/api/control-center` und in der UI als `Keys`-Chip.

## Neue Module

- `01_CORE/system_map/system_map_engine.py`
  - scannt den Workspace unterhalb der Sandbox.
  - erkennt Module, Runner, API-Routen und Agenten.
  - schreibt `01_CORE/system_map/system_map.json`.
  - schreibt Log nach `01_CORE/monitoring/logs/system_map.log`.

- `01_CORE/autopilot/task_generator.py`
  - erzeugt Autopilot-Tasks: `log_cleanup`, `healthcheck`, `backup`, `runner_test`, `system_scan`.
  - schreibt in `01_CORE/queue/queue.json`.
  - erzwingt Generierungsintervall von 10 Minuten.
  - schreibt Log nach `01_CORE/monitoring/logs/autopilot.log`.

- `01_CORE/repair/self_repair_engine.py`
  - prueft: Dashboard, Runner, Queue-Worker, fehlende Dateien, kaputte Skripte.
  - fuehrt Reparaturen aus (Dashboard/Runner/Queue Worker Neustart, Recreate fehlender Dateien).
  - Rollback von Patchsets nur mit `APPROVE_DESTRUCTIVE_STEP`.
  - schreibt Log nach `01_CORE/monitoring/logs/repair.log`.

- `01_CORE/cluster/cluster_config.json`
- `01_CORE/cluster/node_registry.json`
  - Basis fuer Control-/Worker-/Runner-Node-Rollen.

## API-Endpunkte

- `GET /api/system/map`
- `GET /api/system/audit`
- `GET /api/system/improvements`
- `GET /api/system/trust`
- `GET /api/cluster/status`

Implementiert in `01_CORE/monitoring/app/vo3lkr_control_center.py`.

## Governor-Autopilot-Loop

`01_CORE/governor/meta_governor_v3.py` fuehrt pro Zyklus aus:

1. System-Map Scan
2. Task-Generierung (10-Minuten-Intervall)
3. Queue-Priorisierung und Runner-Ausfuehrung
4. Verifikation
5. Fehler-Reparatur bei Fehlschlag
6. Trust-Update (inkl. `repairs`)

Standard-Loop: alle 5 Sekunden.

## Architect XO3

Datei: `01_CORE/governor/architect_xo3.py`

Zyklus (Standard: 60 Sekunden):

1. Architektur scannen
2. Audit ausfuehren
3. Improvement-Plan erzeugen
4. Patchset mit Rollback erzeugen
5. Architekt-Status fuer `meta_governor_v2.py` aktualisieren

Artefakte:

- `01_CORE/system_map/system_architecture.json`
- `01_CORE/system_map/system_audit.json`
- `01_CORE/governor/improvement_plan.json`
- `01_CORE/governor/architecture_status.json`
- `01_CORE/patchsets/<timestamp>_architect_xo3_improvements/`

## GOD Prompt XO4

Datei: `01_CORE/governor/god_prompt_xo4.py`

Funktionen:

- Vollstaendige Meta-Orchestrierung (Scan, Audit, Prompt-Generation, Agent-Kollaboration, Patchset-Erzeugung, Trust-Update)
- Agentenkommunikation als strukturierte JSON-Nachrichten (`agent_bus.json`, `agent_activity.json`)
- Prompt-Library unter `01_CORE/prompts/prompt_library` plus `01_CORE/prompts/prompt_library.json`

Logs:

- `01_CORE/monitoring/logs/god_prompt.log`
- `01_CORE/monitoring/logs/system_audit.log`
- `01_CORE/monitoring/logs/patch_engine.log`
- `01_CORE/monitoring/logs/agent_activity.log`

## Singularity XO5

Datei: `01_CORE/governor/singularity_xo5.py`

Erweiterungen gegenueber XO4:

- explizite Patch-Verifikation (`manifest.json`, `apply.ps1`, `rollback.ps1`)
- integrierter Self-Repair-Zyklus via `01_CORE/repair/self_repair_engine.py`
- Trust-Update inklusive `repairs`
- eigenes Laufzeitlog: `01_CORE/monitoring/logs/singularity.log`

## Memory Engine

Dateipfade unter `01_CORE/memory`:

- `run_history.json`
- `error_history.json`
- `patch_history.json`

Diese Dateien werden durch `meta_governor_v3.py` fortlaufend gepflegt.

## Trust-Regeln

Datei: `01_CORE/trust/trust.json`

Pflichtfelder:

- `trust_score`
- `successful_runs`
- `failed_runs`
- `repairs`

Regeln:

- `trust_score < 0.5` -> manuelle Freigabe erforderlich.
- `trust_score > 0.7` -> Autopilot erlaubt.

## Validierung

Von Repository-Root aus:

```powershell
pwsh -File .\01_CORE\monitoring\scripts\bootstrap_control_center_runtime.ps1
pwsh -File .\01_CORE\monitoring\scripts\start_dashboard.ps1
python .\01_CORE\governor\meta_governor_v3.py --once
$port = (Get-Content .\01_CORE\monitoring\logs\port.txt).Trim()
(Invoke-WebRequest "http://127.0.0.1:$port/api/system/map").StatusCode
(Invoke-WebRequest "http://127.0.0.1:$port/api/cluster/status").StatusCode
```

Oder kontinuierlicher Betrieb:

```powershell
python .\01_CORE\governor\meta_governor_v3.py
$port = (Get-Content .\01_CORE\monitoring\logs\port.txt).Trim()
(Invoke-WebRequest "http://127.0.0.1:$port/api/system/map").StatusCode
(Invoke-WebRequest "http://127.0.0.1:$port/api/cluster/status").StatusCode
```

Erwartung: beide Endpunkte liefern HTTP `200`.
