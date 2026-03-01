# PHASE6_KPI_FRAMEWORK_2026-03-01.md

Status: ACTIVE  
Datum: 2026-03-01  
Scope: Phase-6 P6-02 (`KPI-Framework definieren`)

## Ziel

- Einheitliches KPI-Framework fuer Phase 6 bereitstellen.
- Reliability, Throughput, MTTR und Gate-Stabilitaet mit klaren Schwellen steuern.

## KPI-Dimensionen

1. Reliability
2. Throughput
3. MTTR (Mean Time To Recovery)
4. Gate-Stabilitaet

## KPI-Definitionen

| KPI | Formel | Zielwert (Phase 6) | Warnschwelle | Kritisch |
|---|---|---|---|---|
| Reliability Success Rate | `successful_runs / total_runs` | `>= 0.98` | `< 0.97` | `< 0.95` |
| Throughput Daily Verifies | `verify_runs_per_day` | `>= 20` | `< 15` | `< 10` |
| MTTR Minutes | `sum(recovery_minutes) / incidents` | `<= 30` | `> 35` | `> 45` |
| Gate Stability Pass Rate | `passing_gate_runs / total_gate_runs` | `>= 0.97` | `< 0.95` | `< 0.90` |
| Chaos Weekly Pass Rate | `chaos_pass_runs / chaos_total_runs` | `>= 0.95` | `< 0.92` | `< 0.88` |
| Budget Gate Pass Rate | `budget_pass_runs / budget_total_runs` | `>= 0.98` | `< 0.95` | `< 0.90` |

## Datenquellen

- CI Workflows:
  - `.github/workflows/ci.yml`
  - `.github/workflows/phase5-chaos-resilience-weekly.yml`
  - `.github/workflows/phase5-readiness-gate.yml`
- Reports:
  - `reports/phase5/`
  - `docs/runbooks/*_SNAPSHOT_*.json`

## Erhebungsfrequenz

- Daily: Reliability, Throughput
- Weekly: MTTR-Trend, Chaos Pass Rate, Budget Gate Pass Rate
- Bi-weekly Governance Review: Gesamtbild und Abweichungsanalyse

## Verantwortlichkeiten

- Owner Operations: Datenerhebung, Trendbewertung, Incident-Nachverfolgung
- Owner Engineering: KPI-Definitionen, Gate-Qualitaet, Automationspflege
- Owner Governance: Eskalationsentscheidungen, Ausnahmen, Ledger-Dokumentation

## Eskalationsregeln

- `Warnschwelle` unterschritten/ueberschritten:
  - Ticket + Action Item innerhalb 24h
- `Kritisch` erreicht:
  - Sofortige Eskalation an Ops/Governance
  - Recovery- und Stabilitaetsmassnahmen priorisiert
  - Entscheidung im Ledger dokumentieren

## Review-Cadence

- Weekly KPI Snapshot in Runbook-Evidenz
- Monthly KPI Quality Review und Schwellenvalidierung
- Phase-6 Midterm-Review (P6-09) nutzt dieses Framework als Bewertungsbasis

## Referenzen

- `NEXT_10_TASKS.md`
- `STATUS_REPORT.md`
- `docs/runbooks/PHASE6_KICKOFF_PLAN_2026-03-01.md`
- `docs/runbooks/PHASE6_ENTRY_CRITERIA_2026-03-01.md`
