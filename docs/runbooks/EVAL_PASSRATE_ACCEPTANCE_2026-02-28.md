# EVAL_PASSRATE_ACCEPTANCE_2026-02-28.md

Status: ACCEPTED  
Datum: 2026-02-28  
Kriterium: Phase-4 #1

## Ausgefuehrter Reproduktionslauf

```powershell
python tools/phase4_stability_series.py --runs 50 --label phase4-eval-passrate-core --out-dir reports/phase4 -- python -m eval.run_evaluators --query verify_001 --output eval/results/simulated_artifacts/verify_001 --out-dir .pytest_tmp_run/phase4_eval_core_metric
```

## Ergebnis

- Requested runs: 50
- Executed runs: 50
- Pass: 50
- Fail: 0
- Passrate: 100.0%
- Threshold: >= 70.0%
- Bewertung: PASS
