# PHASE7_KPI_TARGETS_2026-03-01.md

Status: APPROVED  
Datum: 2026-03-01  
Scope: Phase-7 P7-02

## Ziel

- KPI-Targets fuer Phase 7 aus den Phase-6-Baselines ableiten und formal freigeben.

## Ableitungslogik (v1)

- Reliability/Gate-Stability:
  - Ziel wird angehoben (strengere Zielerreichung).
- Throughput:
  - Ziel wird um 10% angehoben.
- MTTR:
  - Ziel-Maximum wird um 10% gesenkt (schnellere Wiederherstellung).

## Ergebnis-Snapshot

- `docs/runbooks/PHASE7_KPI_TARGETS_SNAPSHOT_2026-03-01.json`

## Freigegebene Phase-7 Targets

| KPI | Zielwert (Phase 7) | Warnschwelle | Kritisch |
|---|---|---|---|
| Reliability Success Rate | `>= 0.985` | `< 0.977` | `< 0.965` |
| Throughput Daily Verifies | `>= 22` | `< 17` | `< 12` |
| MTTR Minutes | `<= 27` | `> 31` | `> 39` |
| Gate Stability Pass Rate | `>= 0.98` | `< 0.972` | `< 0.96` |

## Referenzen

- `docs/runbooks/PHASE6_KPI_FRAMEWORK_SNAPSHOT_2026-03-01.json`
- `tools/phase7_kpi_target_derivation.py`
- `tests/test_phase7_kpi_target_derivation.py`
