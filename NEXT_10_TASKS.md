# NEXT_10_TASKS.md

Status: Active Backlog (Phase 6 Activation)
Datum: 2026-03-01
Phase: 6 (ACTIVE)

## Top 10 (Phase 6 Execution)

1. P6-01: Phase-6 Kickoff-Plan mit Scope, Owners und Milestones finalisieren. ✅ (`docs/runbooks/PHASE6_KICKOFF_ACCEPTANCE_2026-03-01.md`)
2. P6-02: Phase-6 KPI-Framework definieren (Reliability, Throughput, MTTR, Gate-Stabilitaet). ✅ (`docs/runbooks/PHASE6_KPI_FRAMEWORK_ACCEPTANCE_2026-03-01.md`)
3. P6-03: Runtime-Resilience-Drills fuer echte Recovery-Pfade automatisieren (nicht nur dry-run). ✅ (`docs/runbooks/PHASE6_RUNTIME_RESILIENCE_ACCEPTANCE_2026-03-01.md`)
4. P6-04: Cross-Agent Shared-State Conflict Resolution v2 designen und validatorisch absichern. ✅ (`docs/runbooks/PHASE6_SHARED_STATE_V2_ACCEPTANCE_2026-03-01.md`)
5. P6-05: Eval-Profil-Versionierung und Change-Impact-Analyse in CI integrieren. ✅ (`docs/runbooks/PHASE6_EVAL_PROFILE_IMPACT_ACCEPTANCE_2026-03-01.md`)
6. P6-06: End-to-End Governance-Dashboard (Phase-4/5/6 Signale) konsolidieren. ✅ (`docs/runbooks/PHASE6_GOVERNANCE_DASHBOARD_ACCEPTANCE_2026-03-01.md`)
7. P6-07: Operator-Runbooks fuer Eskalation/Incident-Kommunikation auf Phase-6-Stand bringen. ✅ (`docs/runbooks/PHASE6_OPERATOR_RUNBOOKS_ACCEPTANCE_2026-03-01.md`)
8. P6-08: Performance-Budget-Trends pro Agent historisieren und Alerting-Schwellen aktivieren. ✅ (`docs/runbooks/PHASE6_AGENT_PERFORMANCE_TREND_ALERT_ACCEPTANCE_2026-03-01.md`)
9. P6-09: Phase-6 Midterm-Readiness-Review inkl. Risiko-Register-Update durchfuehren. ✅ (`docs/runbooks/PHASE6_MIDTERM_READINESS_ACCEPTANCE_2026-03-01.md`)
10. P6-10: Phase-6 Exit-Kriterien und Phase-7 Entry-Gate formal definieren. ✅ (`docs/runbooks/PHASE7_ENTRY_GATE_ACCEPTANCE_2026-03-01.md`)

## Entry/Exit Gates

- Entry Phase 6: Phase-5 Readiness `GO` + Phase-6 Go/No-Go freigegeben. ✅ (`docs/runbooks/PHASE6_GO_NO_GO_2026-03-01.md`)
- Exit Phase 6 (Ziel): Produktionsnahe Resilience-Nachweise, stabile Governance-Trends und formales Phase-7 Entry-Gate.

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
