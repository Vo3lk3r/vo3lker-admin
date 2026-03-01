# PHASE10_KPI_TARGETS_2026-03-01.md

Status: APPROVED  
Datum: 2026-03-01  
Scope: Phase-10 P10-02

## Ziel

- KPI-Targets fuer Phase 10 aus den Phase-9-Baselines ableiten und formal freigeben.

## Ableitungslogik (v1)

- Reliability/Gate-Stability:
  - Ziel wird gegenueber Phase 9 angehoben (strengere Zielerreichung).
- Throughput:
  - Ziel wird um 5% angehoben.
- MTTR:
  - Ziel-Maximum wird um 10% gesenkt (schnellere Wiederherstellung).

## Ergebnis-Snapshot

- `docs/runbooks/PHASE10_KPI_TARGETS_SNAPSHOT_2026-03-01.json`

## Freigegebene Phase-10 Targets

| KPI | Zielwert (Phase 10) | Warnschwelle | Kritisch |
|---|---|---|---|
| Reliability Success Rate | `>= 0.995` | `< 0.99` | `< 0.983` |
| Throughput Daily Verifies | `>= 26` | `< 23` | `< 20` |
| MTTR Minutes | `<= 20` | `> 22` | `> 27` |
| Gate Stability Pass Rate | `>= 0.998` | `< 0.993` | `< 0.986` |

## Referenzen

- `docs/runbooks/PHASE9_KPI_TARGETS_SNAPSHOT_2026-03-01.json`
- `tools/phase10_kpi_target_derivation.py`
- `tests/test_phase10_kpi_target_derivation.py`
