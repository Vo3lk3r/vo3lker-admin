# PHASE5_AGENT_TEST_SUITE_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-5 P5-07

## Ziel

- Agent-Workflow-Tests als dedizierte Suite unter `tests/test_agents/` etablieren.
- Suite als blockierenden CI-Gate aktivieren.

## Umsetzung

1. Neue Agent-Workflow-Suite:
- `tests/test_agents/test_agent_orchestrator_workflow_integration.py`
- Abdeckung:
  - Shared-State-Ergebnisvertrag nach Workflow-Lauf
  - Strukturierte Fehlerbehandlung bei unbekannten Agenten
  - Fehlerpfad bei zyklischen Abhaengigkeiten
  - State-Reset-Verhalten zwischen Workflows

2. CI-Integration:
- `.github/workflows/ci.yml`
- Neuer blockierender Job: `Agent Workflow Suite (blocking)`
- Ausfuehrung: `pytest tests/test_agents -q`
- `core-evaluators` wartet auf `agent-workflow-suite`

## Verifikation

Ausgefuehrt:

```powershell
python -m pytest -q tests/test_agents/test_agent_orchestrator_workflow_integration.py
```

Ergebnis:
- `4 passed`

## Evidenz

- `tests/test_agents/test_agent_orchestrator_workflow_integration.py`
- `.github/workflows/ci.yml`
- `NEXT_10_TASKS.md`
- `STATUS_REPORT.md`

## Abnahmeentscheidung

- P5-07 ist umgesetzt und akzeptiert.
