# VO3LK3R Agent Factory

Diese Komponente erstellt, testet und deployt Agents lokal im Sandbox-Root:
`C:\Users\volke\Vo3lk3r`

## Request erstellen

Request-Datei:
- `01_CORE\agent_factory\requests\agent_requests.json`

Per API:
- `POST /api/agents/request`

Beispielfelder:
- `agent_name`
- `role` (`planner|executor|verifier|repair`)
- `purpose`
- `allowed_actions`
- `risk_ceiling` (`low|med`)

## Build + Test

Per API:
- `POST /api/agents/build` mit `request_id`

Ablauf:
1. Request wird in ein konkretes Template aufgeloest.
2. Agent wird generiert (`agent.py` + `agent.json` unter `01_CORE\agents\<agent_id>\`).
3. Agent-Test laeuft (Schema, Allowlist, Import, `--selftest`).
4. Registry wird aktualisiert:
   - PASS -> `inactive`
   - BLOCK/FAIL -> `blocked`

## Deploy / Stop

Per API:
- `POST /api/agents/deploy` mit `agent_id`
- `POST /api/agents/stop` mit `agent_id`

Deploy-Regeln:
- Nur Registry-Status `inactive` darf deployt werden.
- Guardian-Pruefung vor Start.
- PID-Datei:
  - `01_CORE\agent_factory\deploy\pids\<agent_id>.pid`
- Registry bei Start:
  - `active`

Stop:
- Prozess wird ueber PID beendet.
- Registry wird auf `inactive` gesetzt.

## Wichtige Dateien

- Registry:
  - `01_CORE\agent_factory\registry\agents_registry.json`
- Requests:
  - `01_CORE\agent_factory\requests\agent_requests.json`
- Deploy-Log:
  - `01_CORE\monitoring\logs\agent_factory_deploy.log`
- Test-Log:
  - `01_CORE\monitoring\logs\agent_tests.log`
- Factory-Log:
  - `01_CORE\agent_factory\logs\agent_factory.log`
