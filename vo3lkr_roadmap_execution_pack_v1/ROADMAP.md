# Vo3lk3r Roadmap 2026 — Execution Plan (v1.0, 2026-01-07)

This document turns your roadmap into an actionable backlog with sequencing, dependencies, and acceptance criteria.

## Guiding principles (Vo3lk3r-Governance)
- Safety-first: default read-only, gated writes, explicit allowlists.
- Determinism: evaluation results must be reproducible (same input -> same score).
- Observability early: logs + metrics before distributed scaling.
- Quality automation: pre-commit + CI + evaluators before more features.

## Recommended sequencing changes (critical)
1) Centralized config + typed errors + type hints should start in Phase 1 (foundation), not Phase 2.
2) CI/pre-commit should be Phase 1 (otherwise you ship regressions faster).
3) Health endpoints should be Phase 1/2 if you plan any always-on server (MCP / FastAPI).
4) Security hardening must be before public exposure (tunnel/public MCP).

## Phases (re-scoped into sprints)
### Sprint 0 (2–4h): Repo hygiene (immediate)
- Pre-commit baseline (format/lint)
- CI smoke test (run unit tests, import checks)
- Versioned config entry point (src/config.py) scaffold

### Phase 1 (Q1 2026) — Quick Wins (1–2 weeks)
- SHA256 hash caching (content-addressable)
- Parallel compliance_snapshot iteration (deterministic)
- Centralized config (production-safe)
- Data Integrity Evaluator (invariants + regression checks)

### Phase 2 (Q2 2026) — Quality (3–4 weeks)
- Typed error handling (error taxonomy)
- Completion Rate Evaluator (coverage-style metric)
- Type hints completion (mypy strict-ish profile)
- Azure OpenAI integration for a Semantic Evaluator (behind feature flag)

### Phase 3 (Q3 2026) — Observability (2–3 weeks)
- FastAPI health/readiness endpoints
- Prometheus metrics (+ cardinality control)
- Grafana dashboard (JSON export)
- Alerts (Slack/email) + runbooks

### Phase 4 (Q4 2026) — Scaling (4–8 weeks)
- Container baseline (Dockerfile + compose) then Kubernetes
- Distributed task queue (Celery/Redis) with idempotency + retries
- Web UI (Streamlit) for operators
- Load testing (Locust) with SLO targets

## Definition of Done (DoD)
- Unit tests added for new logic (happy + failure path)
- Audit/event log entries for state changes
- Config is documented and validated
- Evaluator outputs are stable across reruns (given same inputs)
- CI green (lint + type checks + tests)
