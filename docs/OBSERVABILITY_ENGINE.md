# VO3LK3R Observability Engine

Die Observability Engine ist die kanonische Sicht auf Systemzustand, Modulstatus, aktive Findings und Dashboard-Kompatibilitaet.

## Einstieg

```powershell
pwsh -File .\run_observability.ps1
```

## Quellen

- `01_CORE\state_engine\data\current_state.json`
- `01_CORE\state_engine\data\last_runs.json`
- `01_CORE\state_engine\data\module_status.json`
- `01_CORE\agent_registry\data\registry_summary.json`
- `01_CORE\command_bus\data\latest.json`
- `01_CORE\command_bus\data\current_queue.json`
- `04_OUTPUT\output\task_logs\command_bus_hygiene\command_bus_hygiene_*\summary.json`
- `tools\repo_guardian\out\repo_guardian_preflight_latest.json`
- `output\task_logs\healthcheck\healthcheck_*\report.json`
- `04_OUTPUT\output\inventory\latest.json`
- `04_OUTPUT\output\task_logs\openai_migration\latest.json`

## Artefakte

- `01_CORE\observability\data\current_observability.json`
- `01_CORE\observability\data\observability_summary.json`
- `01_CORE\observability\data\observability_history.jsonl`
- `01_CORE\observability\data\latest.json`
- `04_OUTPUT\output\system_reports\observability\obs_<UTCSTAMP>\report.json`
- `04_OUTPUT\output\system_reports\observability\obs_<UTCSTAMP>\summary.md`

## Kompatibilitaet

Fuer bestehende Monitoring-Consumer wird ausserdem aktualisiert:

- `01_CORE\monitoring\system_status.json`

## Statusmodell

- `sync_status`: Status des Observability-Syncs selbst
- `observed_system_status`: zusammengefasster Systemzustand aus der aktuellen State Engine
- `command_bus.queue`: Warteschlangenstatus und letzte Bus-Aktion
- `command_bus.verification`: verifizierte, blockierte und approval-pending Runs
- `command_bus.hygiene`: Legacy-, Backfill- und Normalisierungsstatus

Der Sync selbst darf `ok` sein, auch wenn das beobachtete System `warn` ist.

## Dashboard-Sicht

Die Dashboard-Integration zeigt jetzt zusaetzlich:

- `Verified Runs`
- `Control Plane Health`

Diese Werte kommen aus `01_CORE\observability\data\observability_summary.json`.

Auch die `Control Matrix` zeigt im `System`-Tab jetzt eine eigene kompakte `Control Plane`-Sicht mit:

- Status-Badges fuer `System`, `Queue`, `Verified`, `Blocked`, `Approval` und `Legacy`
- einer Kurzsicht fuer `latest_verification_status`, `last_event` und Modulzaehler
- einem standardmaessig ausgeblendeten Rohdatenblock, der bei Bedarf ueber `Show Raw Detail` geoeffnet werden kann

Die Daten werden read-only ueber `01_CORE\control_matrix\telemetry_server.py` aus
`01_CORE\observability\data\observability_summary.json` bereitgestellt.
