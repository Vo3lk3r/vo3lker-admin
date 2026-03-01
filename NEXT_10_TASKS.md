# NEXT_10_TASKS.md

Status: Active Backlog (Phase 14 Activation)
Datum: 2026-03-01
Phase: 14 (ACTIVE)

## Top 10 (Phase 14 Execution)

1. P14-01: Phase-14 Kickoff-Plan mit Scope, Owners und Milestones formalisieren. ✅
2. P14-02: Phase-14 KPI-Targets aus Phase-13-Baselines ableiten und freigeben. ✅
3. P14-03: Governance-Dashboard um Phase-14 Signale und Trend-Vergleiche erweitern. ✅
4. P14-04: Risiko-Register-Automation um Phase-14-Exit-Indikatoren erweitern. ✅
5. P14-05: Incident-Recovery-Programm auf Cross-Phase-Szenarien (Phase13/Phase14) ausbauen. ✅
6. P14-06: Eval-Lifecycle-Gate fuer Phase 14 auf Exit-Kandidaten absichern. ✅
7. P14-07: Cross-Agent-SLO-Burnrate auf Phase-14-SLO-Ziele nachziehen. ✅
8. P14-08: Compliance-Evidence-Pack auf Phase-14 Release-Readiness ausrichten. ✅
9. P14-09: Phase-14 Midterm-Readiness inkl. Risiko-Rebaseline durchfuehren. ✅
10. P14-10: Phase-14 Exit- und Phase-15 Entry-Gate formal definieren. ✅

## Entry/Exit Gates

- Entry Phase 14: Phase-13 Exit- und Phase-14 Entry-Gate `GO`. ✅ (`docs/runbooks/PHASE14_GO_NO_GO_2026-03-01.md`)
- Exit Phase 14: Formales Phase-15 Entry-Gate liegt mit `GO` vor. ✅ (`docs/runbooks/PHASE15_GO_NO_GO_2026-03-01.md`)

## Phase 4 Aktivierung (Go/No-Go) - Historie

Stand: 2026-02-28
Regel: Phase 4 darf nur gestartet werden, wenn alle Punkte auf `YES` stehen.

1. `YES/NO` P3-Exit erreicht: Eval-Pass-Rate >= 70% in reproduzierbaren Runs.
2. `YES/NO` Multi-Agent-Stabilität nachgewiesen: 20 aufeinanderfolgende Läufe ohne kritischen Fehler.
3. `YES/NO` Shared-State-Verträge versioniert und validiert (Schema + Konfliktregeln + Migrationstest).
4. `YES/NO` CI-Gates finalisiert: blockierende Gates für lint, tests, quality, core-evaluators aktiv.
5. `YES/NO` Performance-Governance aktiv: P95-Regression-Check und Hashing/Cache-Grenzwerte im Gate verankert.
6. `YES/NO` Runbooks vollständig: Incident, Recovery, Rollback und Operator-Checkliste dokumentiert.
7. `YES/NO` Tracing-Ende-zu-Ende verifiziert: TRACEPARENT-Kette über alle Agent-Grenzen.
8. `YES/NO` Flaky-Test-Quote unter Zielwert (<= 2% über letzte 50 CI-Runs).
9. `YES/NO` Decision-Ledger-Eintrag vorhanden: formales Go/No-Go für Phase 4 in `governance/decisions.jsonl`.
10. `YES/NO` Release-Readiness abgeschlossen: Changelog, Tag-Plan, Kommunikations- und Rollout-Plan bestätigt.

## Phase 4 Abschluss (Erledigt)

1. P4-01: Full-Mode-Evaluator-Passrate nachhaltig auf >=70% stabilisieren. ✅
2. P4-02: Shared-State-Contract-v1 als verpflichtenden CI-Check integrieren. ✅
3. P4-03: TRACEPARENT-Audit als Nightly-Job automatisieren. ✅
4. P4-04: Flaky-Report automatisieren (wöchentlich) und Trends versionieren. ✅ (`.github/workflows/flaky-weekly.yml`)
5. P4-05: Performance-Governance-Schwellwerte feinjustieren (P95/Hashing/Cache). ✅ (`config/performance_governance_thresholds.json`)
6. P4-06: Recovery-Drills quartalsweise planen und protokollieren. ✅ (`.github/workflows/recovery-drill-quarterly.yml`)
7. P4-07: Release-Prozess für `v4.0.0-phase4-ready` formalisieren. ✅ (`.github/workflows/phase4-release-preflight.yml`)
8. P4-08: Risiko-Register für verbleibende Eval-Lücken ergänzen. ✅ (`docs/runbooks/PHASE4_EVAL_RISK_REGISTER_2026-03-01.md`)
9. P4-09: Phase-4 KPI-Dashboard für Ops etablieren. ✅ (`.github/workflows/phase4-kpi-dashboard.yml`)
10. P4-10: Phase-5 Entry-Kriterien definieren und abstimmen. ✅ (`docs/runbooks/PHASE5_ENTRY_CRITERIA_2026-03-01.md`)

