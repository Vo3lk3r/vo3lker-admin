# NEXT_10_TASKS.md

Status: Active Backlog (Phase 12 Activation)
Datum: 2026-03-01
Phase: 12 (ACTIVE)

## Top 10 (Phase 12 Execution)

1. P12-01: Phase-12 Kickoff-Plan mit Scope, Owners und Milestones formalisieren. ✅
2. P12-02: Phase-12 KPI-Targets aus Phase-11-Baselines ableiten und freigeben. ✅
3. P12-03: Governance-Dashboard um Phase-12 Signale und Trend-Vergleiche erweitern. ✅
4. P12-04: Risiko-Register-Automation um Phase-12-Exit-Indikatoren erweitern. ✅
5. P12-05: Incident-Recovery-Programm auf Cross-Phase-Szenarien (Phase11/Phase12) ausbauen. ✅
6. P12-06: Eval-Lifecycle-Gate fuer Phase 12 auf Exit-Kandidaten absichern. ✅
7. P12-07: Cross-Agent-SLO-Burnrate auf Phase-12-SLO-Ziele nachziehen. ✅
8. P12-08: Compliance-Evidence-Pack auf Phase-12 Release-Readiness ausrichten. ✅
9. P12-09: Phase-12 Midterm-Readiness inkl. Risiko-Rebaseline durchfuehren. ✅
10. P12-10: Phase-12 Exit- und Phase-13 Entry-Gate formal definieren. ✅

## Entry/Exit Gates

- Entry Phase 12: Phase-11 Exit- und Phase-12 Entry-Gate `GO`. ✅ (`docs/runbooks/PHASE12_GO_NO_GO_2026-03-01.md`)
- Exit Phase 12: Formales Phase-13 Entry-Gate mit stabiler Governance-, Risk- und SLO-Lage. ✅ (`docs/runbooks/PHASE13_GO_NO_GO_2026-03-01.md`)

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
