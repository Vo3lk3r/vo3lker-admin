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

Der Sync selbst darf `ok` sein, auch wenn das beobachtete System `warn` ist.
