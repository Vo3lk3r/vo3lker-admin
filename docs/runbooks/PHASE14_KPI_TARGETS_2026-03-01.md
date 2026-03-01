# phase14_KPI_TARGETS_2026-03-01.md

Status: APPROVED  
Datum: 2026-03-01  
Scope: Phase-14 P14-02

## Ziel

- KPI-Targets fuer Phase 14 aus den Phase-13-Baselines ableiten und formal freigeben.

## Ableitungslogik (v1)

- Reliability/Gate-Stability:
  - Ziel wird gegenueber Phase 13 angehoben (strengere Zielerreichung).
- Throughput:
  - Ziel wird um 4% angehoben.
- MTTR:
  - Ziel-Maximum wird um 5% gesenkt (schnellere Wiederherstellung).

## Ergebnis-Snapshot

- `docs/runbooks/PHASE14_KPI_TARGETS_SNAPSHOT_2026-03-01.json`

## Freigegebene Phase-14 Targets

| KPI | Zielwert (Phase 14) | Warnschwelle | Kritisch |
|---|---|---|---|
| Reliability Success Rate | `>= 0.998` | `< 0.993` | `< 0.986` |
| Throughput Daily Verifies | `>= 29` | `< 26` | `< 23` |
| MTTR Minutes | `<= 17` | `> 19` | `> 24` |
| Gate Stability Pass Rate | `>= 0.998` | `< 0.993` | `< 0.986` |

## Referenzen

- `docs/runbooks/PHASE13_KPI_TARGETS_SNAPSHOT_2026-03-01.json`
- `tools/phase14_kpi_target_derivation.py`
- `tests/test_phase14_kpi_target_derivation.py`

