# Performance Governance Tuning - Acceptance

Datum: 2026-03-01  
Owner: Ops / CI Governance  
Scope: P4-05 (`Performance-Governance-Schwellwerte feinjustieren`)

## Ziel

- Schwellwerte fuer P95/Hashing/Cache zentral konfigurierbar machen.
- CI-Blocking-Gate auf ein strengeres Phase-4-Profil umstellen.

## Umsetzung

- Neue zentrale Konfiguration:
  - `config/performance_governance_thresholds.json`
  - Profile:
    - `default` (legacy-kompatibel)
    - `phase4_strict` (strenger fuer CI-Gate)

- Evaluator erweitert:
  - `eval/evaluators/performance_governance.py`
  - neue Parameter:
    - `thresholds_path`
    - `thresholds_profile`
    - `thresholds` (direkte Overrides)

- CI-Gate aktualisiert:
  - `.github/workflows/ci.yml`
  - `PerformanceGovernanceEvaluator(..., strict_mode=True, thresholds_profile=\"phase4_strict\")`

## Schwellwerte (Phase 4 Strict)

- `p95_regression_multiplier`: `1.45`
- `hashing_ratio_max`: `0.20` (20%)
- `cache_hit_rate_min`: `0.85` (85%)

## Verifikation

1. Unit-Test fuer Profil-Laden vorhanden:
   - `tests/test_performance_governance.py::test_governance_threshold_profile_from_file`
2. CI-Workflow referenziert zentrale Threshold-Config.
3. Evaluator nutzt keine hartkodierten 60%/70%-Grenzen mehr.

## Abnahme

- Ergebnis: `PASS`
- P4-05 Status: `umgesetzt`
