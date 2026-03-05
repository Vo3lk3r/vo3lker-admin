# VO3LK3R Agent Registry

Die Agent Registry ist die kanonische, maschinenlesbare Quelle fuer verfuegbare Agenten, Runner, Pack-Rollen und generierte Factory-Agenten.

## Zweck

- einheitliche Sicht auf aktive und definierte Agent-Artefakte
- klare Rollen, Risikostufen und Ausfuehrungspolitik
- stabile Integration in Orchestrator Core und State Engine

## Einstieg

```powershell
pwsh -File .\run_agent_registry.ps1
```

## Quellen

- `01_CORE\agents\**\agent.json`
- `01_CORE\agents\*.json`
- `01_CORE\agent_templates\*.json`
- `01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1\05_agents\*.txt`
- `01_CORE\runners\runners.json`
- `01_CORE\agent_factory\registry\agents_registry.json`

## Artefakte

- `01_CORE\agent_registry\data\current_registry.json`
- `01_CORE\agent_registry\data\registry_summary.json`
- `01_CORE\agent_registry\data\registry_history.jsonl`
- `01_CORE\agent_registry\data\latest.json`

## Statuslogik

- `ok`: keine Duplikate, keine offensichtlichen Strukturprobleme
- `warn`: fehlende Entry-Points oder JSON-Parsing-Probleme
- `fail`: doppelte Agent-IDs

## Registry-Felder

- `id`, `name`, `kind`, `role`
- `purpose`, `status`, `risk_level`
- `source_path`, `entrypoint`
- `capabilities`, `allowed_tools`, `allowed_actions`
- `input_contract`, `output_contract`
- `execution_policy.network|sandbox|destructive`
- `integrated_with`

## Integration

Der Orchestrator fuehrt die Agent Registry als eigenen Schritt aus. Die State Engine uebernimmt den resultierenden Modulstatus anschliessend in den kanonischen Systemzustand.
