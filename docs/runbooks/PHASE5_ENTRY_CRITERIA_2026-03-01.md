# PHASE5_ENTRY_CRITERIA_2026-03-01.md

Status: ACTIVE  
Datum: 2026-03-01  
Scope: Phase-4 P4-10 (`Phase-5 Entry-Kriterien definieren und abstimmen`)

## Ziel

- Formale, messbare Entry-Kriterien fuer den Uebergang von Phase 4 nach Phase 5.
- Einheitliche Entscheidungslogik mit eindeutiger Evidence-Pflicht.

## Entry-Regel

- Phase 5 darf nur gestartet werden, wenn **alle 10 Kriterien = YES**.
- Fehlende oder veraltete Evidence zaehlt als `NO`.

## Phase-5 Entry Checklist

| # | Kriterium | Status (YES/NO) | Evidence (Pfad/Link) | Owner | Datum |
|---|---|---|---|---|---|
| 1 | Full-Mode-Evaluator-Passrate >= 70% in reproduzierbaren Serien (>= 20 Runs) |  |  |  |  |
| 2 | Shared-State Contract v1 in CI stabil (keine Contract-Verstoesse in letzten 30 Tagen) |  |  |  |  |
| 3 | TRACEPARENT Nightly-Audits stabil (>= 30 aufeinanderfolgende PASS-Runs) |  |  |  |  |
| 4 | Flaky-Rate stabil <= 2% ueber 8 Wochen Trendfenster |  |  |  |  |
| 5 | Performance-Governance-Thresholds fuer 4 Wochen ohne kritische Drift bestaetigt |  |  |  |  |
| 6 | Quartals-Recovery-Drill mindestens 1x real (nicht dry-run) erfolgreich protokolliert |  |  |  |  |
| 7 | Release-Prozess `v4.0.0-phase4-ready` erfolgreich durchlaufen und post-release verifiziert |  |  |  |  |
| 8 | Eval-Risiko-Register ohne HIGH-Risiken oder mit akzeptierter Ausnahmeentscheidung |  |  |  |  |
| 9 | Ops-KPI-Dashboard 8 Wochen kontinuierlich gepflegt (weekly snapshots vorhanden) |  |  |  |  |
|10 | Formale Go/No-Go-Entscheidung fuer Phase 5 im Ledger dokumentiert |  |  |  |  |

## Evidence-Mindeststandard

- Jede Zeile braucht einen konkreten Nachweis:
  - Report-Datei im Repo oder CI-Artefakt mit Run-ID
  - Commit SHA / Workflow-Run
  - Datumsbezug (nicht aelter als 30 Tage, sofern nicht anders angegeben)

## Abstimmungsprozess

1. Ops + Eval + Repo Owner prüfen Kriterien gemeinsam.
2. Offene Punkte als Action Items im Risiko-Register aufnehmen.
3. Finale Entscheidung in `governance/decisions.jsonl` (GO/NO_GO) protokollieren.

## Entscheidungsblock

- Gesamtstatus: `GO` / `NO_GO`
- Kurzbegruendung:
- Freigabedatum:
- Entscheider:

## Referenzen

- `docs/runbooks/PHASE4_READINESS_REPORT_2026-02-28.md`
- `docs/runbooks/PHASE4_EVAL_RISK_REGISTER_2026-03-01.md`
- `docs/runbooks/PHASE4_KPI_DASHBOARD_PLAN_2026-03-01.md`
