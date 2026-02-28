# NEXT_10_TASKS.md

Status: Active Backlog (Phase 3)
Datum: 2026-02-28
Phase: 3 (ACTIVE)

## Top 10 (Phase 3 Execution)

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
