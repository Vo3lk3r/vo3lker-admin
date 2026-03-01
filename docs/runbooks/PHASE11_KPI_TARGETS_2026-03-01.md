# PHASE11_KPI_TARGETS_2026-03-01.md

Status: APPROVED  
Datum: 2026-03-01  
Scope: Phase-11 P11-02

## Ziel

- KPI-Targets fuer Phase 11 aus den Phase-10-Baselines ableiten und formal freigeben.

## Ableitungslogik (v1)

- Reliability/Gate-Stability:
  - Ziel wird gegenueber Phase 10 angehoben (strengere Zielerreichung).
- Throughput:
  - Ziel wird um 4% angehoben.
- MTTR:
  - Ziel-Maximum wird um 5% gesenkt (schnellere Wiederherstellung).

## Ergebnis-Snapshot

- `docs/runbooks/PHASE11_KPI_TARGETS_SNAPSHOT_2026-03-01.json`

## Freigegebene Phase-11 Targets

| KPI | Zielwert (Phase 11) | Warnschwelle | Kritisch |
|---|---|---|---|
| Reliability Success Rate | `>= 0.996` | `< 0.991` | `< 0.984` |
| Throughput Daily Verifies | `>= 27` | `< 24` | `< 21` |
| MTTR Minutes | `<= 19` | `> 21` | `> 26` |
| Gate Stability Pass Rate | `>= 0.998` | `< 0.993` | `< 0.986` |

## Referenzen

- `docs/runbooks/PHASE10_KPI_TARGETS_SNAPSHOT_2026-03-01.json`
- `tools/phase11_kpi_target_derivation.py`
- `tests/test_phase11_kpi_target_derivation.py`
