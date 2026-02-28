# NEXT_10_TASKS.md

Status: Active Backlog (Phase 4)
Datum: 2026-02-28
Phase: 4 (ACTIVE)

## Top 10 (Phase 4 Execution)

1. P3-01: Parallel Agent Execution aktivieren (Compliance + Content Build) inkl. deterministischer Reihenfolge-Absicherung.
2. P3-02: Shared-State Contracts härten (`src/shared_state.py`) mit klaren Keys, Versionierung und Konfliktregeln.
3. P3-03: Agent-to-Agent Übergaben standardisieren (Input/Output-Schema + Validierung).
4. P3-04: Distributed Tracing über Agent-Grenzen erweitern (Span-Korrelation, TRACEPARENT-Ende-zu-Ende).
5. P3-05: Evaluation-Pass-Rate verbessern (Baseline 46.4% -> Ziel >=70%).
6. P3-06: Semantic-Quality Evaluator robustifizieren (AI + Fallback-Konsistenz, deterministische Cache-Nutzung).
7. P3-07: Performance-Governance Schwellen verifizieren (P95, Hashing-Ratio, Cache-Hit-Rate) mit Runbook-Alarmtexten.
8. P3-08: CI-Gates für Phase 3 konsolidieren (smoke/quality/lint/tests + klare Blocking-Regeln).
9. P3-09: Dokumentationsabgleich (AGENTS.md, docs/EVALUATORS.md, README) auf aktuellen Code-Stand.
10. P3-10: Release-Readiness für Phase-3-Baseline (Tag/Changelog/PR-Template/Abnahme-Checkliste).

## Entry/Exit Gates

- Entry Phase 3: verify grün, Orchestrator + Shared State im Repo, Integrations-Tests vorhanden. ✅
- Exit Phase 3 (Ziel): Pass-Rate >=70%, stabile Multi-Agent-Läufe, dokumentierte Betriebs- und Recovery-Runbooks.

## Phase 4 Aktivierung (Go/No-Go)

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

## Next 10 in Phase 4

1. P4-01: Full-Mode-Evaluator-Passrate nachhaltig auf >=70% stabilisieren.
2. P4-02: Shared-State-Contract-v1 als verpflichtenden CI-Check integrieren.
3. P4-03: TRACEPARENT-Audit als Nightly-Job automatisieren.
4. P4-04: Flaky-Report automatisieren (wöchentlich) und Trends versionieren. ✅ (`.github/workflows/flaky-weekly.yml`)
5. P4-05: Performance-Governance-Schwellwerte feinjustieren (P95/Hashing/Cache). ✅ (`config/performance_governance_thresholds.json`)
6. P4-06: Recovery-Drills quartalsweise planen und protokollieren. ✅ (`.github/workflows/recovery-drill-quarterly.yml`)
7. P4-07: Release-Prozess für `v4.0.0-phase4-ready` formalisieren. ✅ (`.github/workflows/phase4-release-preflight.yml`)
8. P4-08: Risiko-Register für verbleibende Eval-Lücken ergänzen. ✅ (`docs/runbooks/PHASE4_EVAL_RISK_REGISTER_2026-03-01.md`)
9. P4-09: Phase-4 KPI-Dashboard für Ops etablieren. ✅ (`.github/workflows/phase4-kpi-dashboard.yml`)
10. P4-10: Phase-5 Entry-Kriterien definieren und abstimmen. ✅ (`docs/runbooks/PHASE5_ENTRY_CRITERIA_2026-03-01.md`)
