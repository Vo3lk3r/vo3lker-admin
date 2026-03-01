# PHASE9_KPI_TARGETS_2026-03-01.md

Status: APPROVED  
Datum: 2026-03-01  
Scope: Phase-9 P9-02

## Ziel

- KPI-Targets fuer Phase 9 aus den Phase-8-Baselines ableiten und formal freigeben.

## Ableitungslogik (v1)

- Reliability/Gate-Stability:
  - Ziel wird gegenueber Phase 8 angehoben (strengere Zielerreichung).
- Throughput:
  - Ziel wird um 5% angehoben.
- MTTR:
  - Ziel-Maximum wird um 8% gesenkt (schnellere Wiederherstellung).

## Ergebnis-Snapshot

- `docs/runbooks/PHASE9_KPI_TARGETS_SNAPSHOT_2026-03-01.json`

## Freigegebene Phase-9 Targets

| KPI | Zielwert (Phase 9) | Warnschwelle | Kritisch |
|---|---|---|---|
| Reliability Success Rate | `>= 0.993` | `< 0.987` | `< 0.978` |
| Throughput Daily Verifies | `>= 25` | `< 22` | `< 19` |
| MTTR Minutes | `<= 22` | `> 24` | `> 30` |
| Gate Stability Pass Rate | `>= 0.995` | `< 0.989` | `< 0.98` |

## Referenzen

- `docs/runbooks/PHASE8_KPI_TARGETS_SNAPSHOT_2026-03-01.json`
- `tools/phase9_kpi_target_derivation.py`
- `tests/test_phase9_kpi_target_derivation.py`
