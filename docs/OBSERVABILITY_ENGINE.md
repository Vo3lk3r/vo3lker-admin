# VO3LK3R Observability Engine

Die Observability Engine ist die kanonische Sicht auf Systemzustand, Modulstatus, aktive Findings und Dashboard-Kompatibilitaet.

## Einstieg

```powershell
pwsh -File .\run_observability.ps1
```

Windows host note:

- If local execution policy blocks direct `.ps1` entrypoints, prefer the `.cmd` launchers for healthcheck and command-bus workflows and keep observability on `pwsh`.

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

Offizieller lokaler Startpfad fuer diesen Telemetry-Server:

```powershell
pwsh -File .\run_control_matrix_telemetry.ps1
```

Oder auf restriktiven Windows-Hosts:

```powershell
.\run_control_matrix_telemetry.cmd
```

Default-Endpunkt:

- `http://127.0.0.1:8788/api/system/observability`
- PID-Datei: `01_CORE\control_matrix\monitoring\telemetry_server.pid`
- Logs: `01_CORE\control_matrix\monitoring\telemetry_server.log` und `telemetry_server.err.log`

Lifecycle-Hilfen:

```powershell
pwsh -File .\status_control_matrix_telemetry.ps1
pwsh -File .\stop_control_matrix_telemetry.ps1
```

Fuer den normalen Host-Check der aktuellen Control-Plane-Expose reicht jetzt:

```powershell
pwsh -File .\01_CORE\control_matrix\verify_control_plane_endpoints.ps1 -MatrixBaseUrl http://127.0.0.1:8788
```

Der Helper prueft:

- `GET /api/dashboard`
- `GET /api/system/observability`

und bestaetigt, dass der `agent_kernel`-Block auf beiden API-Pfaden sichtbar ist.

## Healthcheck Compatibility Notes

The healthcheck is allowed to report `pass` for compatibility-degraded host situations when a safe fallback keeps the metric valid.

Examples:

- blocked CIM access can still yield valid memory and uptime data through native Windows APIs
- missing local `Test-Json` support can still yield valid schema checks through `pwsh`
- blocked Defender preference reads remain non-fatal because exclusion reporting is optional and masked

By contrast, `git_uncommitted` remains a `warn` result because it reflects live repository state, not host compatibility.
