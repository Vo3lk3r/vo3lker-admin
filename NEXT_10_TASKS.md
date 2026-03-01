# NEXT_10_TASKS.md

Status: Active Backlog (Phase 7 Activation)
Datum: 2026-03-01
Phase: 7 (ACTIVE)

## Top 10 (Phase 7 Execution)

1. P7-01: Phase-7 Kickoff-Plan mit Scope, Owners und Milestones formalisieren. ✅ (`docs/runbooks/PHASE7_KICKOFF_ACCEPTANCE_2026-03-01.md`)
2. P7-02: Phase-7 KPI-Targets aus Phase-6-Baselines ableiten und freigeben. ✅ (`docs/runbooks/PHASE7_KPI_TARGETS_ACCEPTANCE_2026-03-01.md`)
3. P7-03: Governance-Dashboard um Phase-7-Signale und Trend-Vergleiche erweitern. ✅ (`docs/runbooks/PHASE7_GOVERNANCE_DASHBOARD_ACCEPTANCE_2026-03-01.md`)
4. P7-04: Risiko-Register-Automation (Triage-Regeln + Aging-Alerts) integrieren. ✅ (`docs/runbooks/PHASE7_RISK_REGISTER_AUTOMATION_ACCEPTANCE_2026-03-01.md`)
5. P7-05: Incident-Recovery-Drills als szenariobasiertes Monatsprogramm ausbauen. ✅ (`docs/runbooks/PHASE7_INCIDENT_RECOVERY_MONTHLY_PROGRAM_ACCEPTANCE_2026-03-01.md`)
6. P7-06: Eval-Profil-Lifecycle (Deprecation/Promotion) mit Policy-Gate absichern. ✅ (`docs/runbooks/PHASE7_EVAL_PROFILE_LIFECYCLE_ACCEPTANCE_2026-03-01.md`)
7. P7-07: Cross-Agent-SLO-Tracking mit Owner-Eskalationspfaden operationalisieren. ✅ (`docs/runbooks/PHASE7_CROSS_AGENT_SLO_TRACKING_ACCEPTANCE_2026-03-01.md`)
8. P7-08: Compliance-Evidence-Pack fuer Quartals-Review standardisieren. ✅ (`docs/runbooks/PHASE7_COMPLIANCE_EVIDENCE_PACK_ACCEPTANCE_2026-03-01.md`)
9. P7-09: Phase-7 Midterm-Readiness inkl. Risiko-Rebaseline durchfuehren. ✅ (`docs/runbooks/PHASE7_MIDTERM_READINESS_ACCEPTANCE_2026-03-01.md`)
10. P7-10: Phase-7 Exit- und Phase-8 Entry-Gate formal definieren. ✅ (`docs/runbooks/PHASE7_EXIT_PHASE8_ENTRY_GATE_ACCEPTANCE_2026-03-01.md`)

## Entry/Exit Gates

- Entry Phase 7: Phase-6 Exit- und Phase-7 Entry-Gate `GO`. ✅ (`docs/runbooks/PHASE7_GO_NO_GO_2026-03-01.md`)
- Exit Phase 7 (Ziel): Produktionsreife Governance-Automation, risikoarme Trendlage und formales Phase-8 Entry-Gate.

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
