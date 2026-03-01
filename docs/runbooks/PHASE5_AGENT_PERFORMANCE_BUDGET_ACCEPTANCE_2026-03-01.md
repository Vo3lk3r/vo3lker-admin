# PHASE5_AGENT_PERFORMANCE_BUDGET_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-5 P5-09

## Ziel

- Performance-Budgets pro Agent definieren und als blockierenden Governance-Check in CI aktivieren.

## Umsetzung

1. Budget-Konfiguration:
- `config/agent_performance_budgets.json`
- Profil `phase5_default` mit Budgetgrenzen fuer:
  - `compliance`
  - `content_build`
  - `autopilot`

2. Budget-Gate Tool:
- `tools/phase5_agent_performance_budget_gate.py`
- Checks:
  - Laufzeitbudget pro Agent (`max_duration_seconds`)
  - Retry-Budget pro Agent (`max_retries`)
  - Pflichtagenten vorhanden (`required_agents`)
- Strikter Exit-Code:
  - `0` bei PASS
  - `10` bei FAIL in `--strict` Mode

3. CI-Integration:
- `.github/workflows/ci.yml`
- Neuer blockierender Job:
  - `Agent Performance Budget Gate (blocking)`
- `core-evaluators` haengt zusaetzlich von diesem Job ab.

4. Testabdeckung:
- `tests/test_phase5_agent_performance_budget_gate.py`
- Verifiziert:
  - PASS-Pfad in strict mode
  - FAIL-Pfad bei Budgetverletzung + fehlendem Pflichtagenten

## Verifikation

Ausgefuehrt:

```powershell
python tools/phase5_agent_performance_budget_gate.py --budgets config/agent_performance_budgets.json --metrics docs/runbooks/PHASE5_AGENT_PERFORMANCE_METRICS_2026-03-01.json --profile phase5_default --out-json docs/runbooks/PHASE5_AGENT_PERFORMANCE_BUDGET_SNAPSHOT_2026-03-01.json --out-md docs/runbooks/PHASE5_AGENT_PERFORMANCE_BUDGET_SNAPSHOT_2026-03-01.md --strict
python -m pytest -q tests/test_phase5_agent_performance_budget_gate.py
```

Ergebnis:
- Budget-Gate Status: `PASS`
- Violations: `0`
- Teststatus: `2 passed`

## Evidenz

- `config/agent_performance_budgets.json`
- `tools/phase5_agent_performance_budget_gate.py`
- `tests/test_phase5_agent_performance_budget_gate.py`
- `.github/workflows/ci.yml`
- `docs/runbooks/PHASE5_AGENT_PERFORMANCE_METRICS_2026-03-01.json`
- `docs/runbooks/PHASE5_AGENT_PERFORMANCE_BUDGET_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE5_AGENT_PERFORMANCE_BUDGET_SNAPSHOT_2026-03-01.md`

## Abnahmeentscheidung

- P5-09 ist umgesetzt und akzeptiert.
