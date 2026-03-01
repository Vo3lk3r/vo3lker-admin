# NEXT_10_TASKS.md

Status: Active Backlog (Phase 5 Kickoff)
Datum: 2026-03-01
Phase: 5 (ACTIVE)

## Top 10 (Phase 5 Execution)

1. P5-01: Phase-5 Kickoff-Plan finalisieren (Scope, Owners, Milestones, Risikoannahmen).
2. P5-02: Full-Mode-Eval-Passrate von >=70% auf >=80% steigern (stabile 20-Run-Serie). ✅ (`docs/runbooks/PHASE5_EVAL_PASSRATE_ACCEPTANCE_2026-03-01.md`)
3. P5-03: Semantic-Quality-Robustheit erhöhen (AI/Fallback-Parität + deterministische Heuristik-Tests). ✅ (`docs/runbooks/PHASE5_SEMANTIC_ROBUSTNESS_ACCEPTANCE_2026-03-01.md`)
4. P5-04: Domain-spezifische Evaluator-Templates einführen (min. 2 neue Evaluator-Profile). ✅ (`docs/runbooks/PHASE5_EVALUATOR_PROFILE_ACCEPTANCE_2026-03-01.md`)
5. P5-05: Real-time Eval-Feedback in `vo3lkr.ps1 verify` integrieren (kompakte Metrik-Ausgabe). ✅ (`docs/runbooks/PHASE5_VERIFY_EVAL_FEEDBACK_ACCEPTANCE_2026-03-01.md`)
6. P5-06: Distributed Tracing in Multi-Container-Szenario nachweisen (Trace-Kette + Runbook). ✅ (`docs/runbooks/PHASE5_MULTICONTAINER_TRACE_ACCEPTANCE_2026-03-01.md`)
7. P5-07: Agent-Test-Suite ausbauen (`tests/test_agents/`) mit Workflow-Integrationstests. ✅ (`docs/runbooks/PHASE5_AGENT_TEST_SUITE_ACCEPTANCE_2026-03-01.md`)
8. P5-08: Chaos-Resilience-Testpaket fuer Agent-Ausfaelle und Recovery-Pfade erstellen. ✅ (`docs/runbooks/PHASE5_CHAOS_RESILIENCE_ACCEPTANCE_2026-03-01.md`)
9. P5-09: Performance-Budget pro Agent festlegen und in CI als Governance-Check spiegeln. ✅ (`docs/runbooks/PHASE5_AGENT_PERFORMANCE_BUDGET_ACCEPTANCE_2026-03-01.md`)
10. P5-10: Phase-5 Readiness-Report + Phase-6 Entry-Gate vorbereiten (formal GO/NO_GO). ✅ (`docs/runbooks/PHASE5_READINESS_PHASE6_GATE_ACCEPTANCE_2026-03-01.md`)

## Entry/Exit Gates

- Entry Phase 5: Phase-4 Go/No-Go `GO` + Phase-5 Entry-Kriterien definiert. ✅
- Exit Phase 5 (Ziel): Eval-Qualitaet auf neuem Niveau (>=80%), belastbare Agent-Resilience, erweiterte Tracing- und Governance-Nachweise. ✅ (Readiness Report: `docs/runbooks/PHASE5_READINESS_REPORT_2026-03-01.md`)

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
