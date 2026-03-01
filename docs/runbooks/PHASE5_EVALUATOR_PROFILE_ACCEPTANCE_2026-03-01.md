# PHASE5_EVALUATOR_PROFILE_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-5 P5-04

## Ziel

- Domain-spezifische Evaluator-Templates produktiv einfuehren (mindestens 2 Profile).

## Umgesetzte Profile

1. `compliance_gate_v1`
- Datei: `eval/profiles/compliance_gate_v1.json`
- Fokus: Compliance-zentrierte Bewertung mit `data_integrity`, `completion_rate`, `step_accuracy`, `semantic_quality`

2. `release_readiness_v1`
- Datei: `eval/profiles/release_readiness_v1.json`
- Fokus: Release-Readiness mit erweitertem Set inkl. `performance_governance` und `cost_governance`

## Runner-Erweiterung

- `eval/run_evaluators.py` unterstuetzt jetzt:
  - `--profile <name|path>`
  - `--profile-dir <dir>`
- Profile steuern Evaluator-Auswahl und Status-Policies.
- Ausgabe enthaelt `profile` und `profile_policy` inkl. Violations.

## Verifikation

Ausgefuehrte Commands:

```powershell
python -m eval.run_evaluators --query verify_001 --output eval/results/simulated_artifacts/verify_001 --out-dir .pytest_tmp_run/p5_profile_probe --profile compliance_gate_v1
python -m eval.run_evaluators --query verify_001 --output eval/results/simulated_artifacts/verify_001 --out-dir .pytest_tmp_run/p5_profile_probe_release --profile release_readiness_v1
python -m pytest -q tests/test_evaluator_profiles.py
```

Ergebnis:
- Profile-Runner-Aufrufe: `pass`
- Profil-Unit-Tests: `2 passed`

## Evidenz

- `eval/profiles/compliance_gate_v1.json`
- `eval/profiles/release_readiness_v1.json`
- `eval/run_evaluators.py`
- `tests/test_evaluator_profiles.py`
- `docs/runbooks/PHASE5_PROFILE_COMPLIANCE_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE5_PROFILE_RELEASE_SNAPSHOT_2026-03-01.json`
- `docs/EVALUATORS.md`

## Abnahmeentscheidung

- P5-04 ist umgesetzt und akzeptiert.