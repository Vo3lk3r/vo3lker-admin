# PHASE12_KPI_TARGETS_2026-03-01.md

Status: APPROVED  
Datum: 2026-03-01  
Scope: Phase-12 P12-02

## Ziel

- KPI-Targets fuer Phase 12 aus den Phase-11-Baselines ableiten und formal freigeben.

## Ableitungslogik (v1)

- Reliability/Gate-Stability:
  - Ziel wird gegenueber Phase 11 angehoben (strengere Zielerreichung).
- Throughput:
  - Ziel wird um 4% angehoben.
- MTTR:
  - Ziel-Maximum wird um 5% gesenkt (schnellere Wiederherstellung).

## Ergebnis-Snapshot

- `docs/runbooks/PHASE12_KPI_TARGETS_SNAPSHOT_2026-03-01.json`

## Freigegebene Phase-12 Targets

| KPI | Zielwert (Phase 12) | Warnschwelle | Kritisch |
|---|---|---|---|
| Reliability Success Rate | `>= 0.997` | `< 0.992` | `< 0.985` |
| Throughput Daily Verifies | `>= 28` | `< 25` | `< 22` |
| MTTR Minutes | `<= 18` | `> 20` | `> 25` |
| Gate Stability Pass Rate | `>= 0.998` | `< 0.993` | `< 0.986` |

## Referenzen

- `docs/runbooks/PHASE11_KPI_TARGETS_SNAPSHOT_2026-03-01.json`
- `tools/phase12_kpi_target_derivation.py`
- `tests/test_phase12_kpi_target_derivation.py`
