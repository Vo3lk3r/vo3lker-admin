# PHASE16_KPI_TARGETS_2026-03-07.md

Status: APPROVED  
Datum: 2026-03-07  
Scope: Phase-16 P16-02

## Ziel

- KPI-Targets fuer Phase 16 aus den Phase-15-Baselines ableiten und formal freigeben.

## Ableitungslogik (v1)

- Reliability/Gate-Stability:
  - Ziel wird gegenueber Phase 15 angehoben (strengere Zielerreichung).
- Throughput:
  - Ziel wird um 4% angehoben.
- MTTR:
  - Ziel-Maximum wird um 5% gesenkt (schnellere Wiederherstellung).

## Ergebnis-Snapshot

- `docs/runbooks/PHASE16_KPI_TARGETS_SNAPSHOT_2026-03-01.json`

## Freigegebene Phase-16 Targets

| KPI | Zielwert (Phase 16) | Warnschwelle | Kritisch |
|---|---|---|---|
| Reliability Success Rate | `>= 0.999` | `< 0.994` | `< 0.987` |
| Throughput Daily Verifies | `>= 31` | `< 28` | `< 25` |
| MTTR Minutes | `<= 15` | `> 17` | `> 22` |
| Gate Stability Pass Rate | `>= 0.998` | `< 0.993` | `< 0.986` |

## Referenzen

- `docs/runbooks/PHASE16_KPI_TARGETS_SNAPSHOT_2026-03-01.json`
- `tools/phase16_kpi_target_derivation.py`
- `tests/test_phase16_kpi_target_derivation.py`


