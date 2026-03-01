# PHASE8_KPI_TARGETS_2026-03-01.md

Status: APPROVED  
Datum: 2026-03-01  
Scope: Phase-8 P8-02

## Ziel

- KPI-Targets fuer Phase 8 aus den Phase-7-Baselines ableiten und formal freigeben.

## Ableitungslogik (v1)

- Reliability/Gate-Stability:
  - Ziel wird gegenueber Phase 7 angehoben (strengere Zielerreichung).
- Throughput:
  - Ziel wird um 8% angehoben.
- MTTR:
  - Ziel-Maximum wird um 10% gesenkt (schnellere Wiederherstellung).

## Ergebnis-Snapshot

- `docs/runbooks/PHASE8_KPI_TARGETS_SNAPSHOT_2026-03-01.json`

## Freigegebene Phase-8 Targets

| KPI | Zielwert (Phase 8) | Warnschwelle | Kritisch |
|---|---|---|---|
| Reliability Success Rate | `>= 0.99` | `< 0.983` | `< 0.972` |
| Throughput Daily Verifies | `>= 24` | `< 20` | `< 16` |
| MTTR Minutes | `<= 24` | `> 27` | `> 34` |
| Gate Stability Pass Rate | `>= 0.99` | `< 0.983` | `< 0.972` |

## Referenzen

- `docs/runbooks/PHASE7_KPI_TARGETS_SNAPSHOT_2026-03-01.json`
- `tools/phase8_kpi_target_derivation.py`
- `tests/test_phase8_kpi_target_derivation.py`
