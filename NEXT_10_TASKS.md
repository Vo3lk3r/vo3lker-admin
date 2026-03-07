# NEXT_10_TASKS.md

Status: Active Backlog (Phase 17 Activation)
Datum: 2026-03-07
Phase: 16 (COMPLETE) → 17 (NEXT)

## Top 10 (Phase 17 – Next)

1. P17-01: Phase-17 Kickoff-Plan mit Scope, Owners und Milestones formalisieren.
2. P17-02: Phase-17 KPI-Targets aus Phase-16-Baselines ableiten und freigeben.
3. P17-03: Governance-Dashboard um Phase-17 Signale und Trend-Vergleiche erweitern.
4. P17-04: Risiko-Register-Automation um Phase-17-Exit-Indikatoren erweitern.
5. P17-05: Incident-Recovery-Programm auf Cross-Phase-Szenarien (Phase16/Phase17) ausbauen.
6. P17-06: Eval-Lifecycle-Gate fuer Phase 17 auf Exit-Kandidaten absichern.
7. P17-07: Cross-Agent-SLO-Burnrate auf Phase-17-SLO-Ziele nachziehen.
8. P17-08: Compliance-Evidence-Pack auf Phase-17 Release-Readiness ausrichten.
9. P17-09: Phase-17 Midterm-Readiness inkl. Risiko-Rebaseline durchfuehren.
10. P17-10: Phase-17 Exit- und Phase-18 Entry-Gate formal definieren.

## Entry/Exit Gates (Phase 17)

- Entry Phase 17: Phase-16 Exit- und Phase-17 Entry-Gate (siehe `reports/phase16/phase17_entry_gate_latest.json`).
- Exit Phase 17 (Ziel): Formales Phase-18 Entry-Gate mit stabiler Governance-, Risk- und SLO-Lage.

## Phase 16 Abschluss (Erledigt)

1. P16-01: Phase-16 Kickoff-Plan mit Scope, Owners und Milestones formalisieren. ✅
2. P16-02: Phase-16 KPI-Targets aus Phase-15-Baselines ableiten und freigeben. ✅
3. P16-03: Governance-Dashboard um Phase-16 Signale und Trend-Vergleiche erweitern. ✅
4. P16-04: Risiko-Register-Automation um Phase-16-Exit-Indikatoren erweitern. ✅
5. P16-05: Incident-Recovery-Programm auf Cross-Phase-Szenarien (Phase15/Phase16) ausbauen. ✅
6. P16-06: Eval-Lifecycle-Gate fuer Phase 16 auf Exit-Kandidaten absichern. ✅
7. P16-07: Cross-Agent-SLO-Burnrate auf Phase-16-SLO-Ziele nachziehen. ✅
8. P16-08: Compliance-Evidence-Pack auf Phase-16 Release-Readiness ausrichten. ✅
9. P16-09: Phase-16 Midterm-Readiness inkl. Risiko-Rebaseline durchfuehren. ✅
10. P16-10: Phase-16 Exit- und Phase-17 Entry-Gate formal definieren. ✅

## Entry/Exit Gates (Phase 16, archiviert)

- Entry Phase 16: Phase-15 Exit- und Phase-16 Entry-Gate `GO`. ✅ (`docs/runbooks/PHASE15_EXIT_PHASE16_ENTRY_GATE_2026-03-01.md`)
- Exit Phase 16: Phase-17 Entry-Gate formal definiert. ✅ (`docs/runbooks/PHASE16_EXIT_PHASE17_ENTRY_GATE_2026-03-07.md`)

## Phase 15 Abschluss (Erledigt)

1. P15-01: Phase-15 Kickoff-Plan mit Scope, Owners und Milestones formalisieren. ✅
2. P15-02: Phase-15 KPI-Targets aus Phase-14-Baselines ableiten und freigeben. ✅
3. P15-03: Governance-Dashboard um Phase-15 Signale und Trend-Vergleiche erweitern. ✅
4. P15-04: Risiko-Register-Automation um Phase-15-Exit-Indikatoren erweitern. ✅
5. P15-05: Incident-Recovery-Programm auf Cross-Phase-Szenarien (Phase14/Phase15) ausbauen. ✅
6. P15-06: Eval-Lifecycle-Gate fuer Phase 15 auf Exit-Kandidaten absichern. ✅
7. P15-07: Cross-Agent-SLO-Burnrate auf Phase-15-SLO-Ziele nachziehen. ✅
8. P15-08: Compliance-Evidence-Pack auf Phase-15 Release-Readiness ausrichten. ✅
9. P15-09: Phase-15 Midterm-Readiness inkl. Risiko-Rebaseline durchfuehren. ✅
10. P15-10: Phase-15 Exit- und Phase-16 Entry-Gate formal definieren. ✅

## Entry/Exit Gates (Phase 15, archiviert)

- Entry Phase 15: Phase-14 Exit- und Phase-15 Entry-Gate `GO`. ✅ (`docs/runbooks/PHASE15_GO_NO_GO_2026-03-01.md`)
- Exit Phase 15: Phase-16 Entry-Gate `GO`. ✅ (`docs/runbooks/PHASE15_EXIT_PHASE16_ENTRY_GATE_2026-03-01.md`)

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









