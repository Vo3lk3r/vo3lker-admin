# Master Task List: vo3lkr-setup-check

Stand: 2026-02-11
Scope: Nur Erweiterungen und Verbesserungen, die kostenlos umsetzbar sind (OSS, Built-in Tools, vorhandene Infrastruktur).

## Bereich 1: Core Runtime und Architektur (10 Tasks)
- [ ] CORE-01: Einheitliches Config-Loading fuer alle Entry Points (`setup_check.py`, `mcp_server.py`, `agent_orchestrator.py`) erzwingen.
- [ ] CORE-02: Zentrale Fehlerklassen fuer Runtime-, Config- und IO-Fehler einführen.
- [ ] CORE-03: Retry-Policy als wiederverwendbares Utility kapseln (exponentiell, jitter, max attempts).
- [ ] CORE-04: Striktes Typing in Kernmodulen erhöhen (`mypy/pyright` clean in `src/`).
- [ ] CORE-05: Modulgrenzen dokumentieren (wer darf welche Layer importieren).
- [ ] CORE-06: Dead-Code-Scan per `ruff --select F401,F841` in Quality Gate aufnehmen.
- [ ] CORE-07: Standardisierte Exit Codes fuer CLI-Entrypoints definieren und testen.
- [ ] CORE-08: Konsistente Dateipfade per `pathlib` statt gemischter String-Pfade.
- [ ] CORE-09: Globale Konstanten zentralisieren (`src/constants.py`).
- [ ] CORE-10: Minimaler Architektur-Healthcheck (`python src/setup_check.py`) als Pflichtcheck fuer lokale Changes.

## Bereich 2: Agenten und Orchestrierung (10 Tasks)
- [ ] AGENT-01: Einheitliches Agent-Interface validieren (Input, Output, Fehlerformat).
- [ ] AGENT-02: Guardrail-Checks vor Agent-Execution erzwingen (Budget, Allowlist, Policy).
- [ ] AGENT-03: Orchestrator-DAG Validierung erweitern (Zyklen, fehlende Knoten, ungültige Abhaengigkeiten).
- [ ] AGENT-04: Agent-Retry nur fuer transient errors aktivieren, nicht fuer policy violations.
- [ ] AGENT-05: Standardisierte Agent-Telemetriefelder (`run_id`, `agent_id`, `duration_ms`, `status`).
- [ ] AGENT-06: Fallback-Regeln fuer `GeneralistAgent` klar definieren und testen.
- [ ] AGENT-07: Timeouts pro Agent konfigurierbar machen (env + defaults).
- [ ] AGENT-08: Mock-/Stub-Agenten klar kennzeichnen, um produktive Verwechslung zu vermeiden.
- [ ] AGENT-09: Event-Bus Hooks dokumentieren und mit Contract-Tests absichern.
- [ ] AGENT-10: Agent-Roster in `AGENTS.md` gegen reale Implementierungen automatisch verifizieren.

## Bereich 3: Testing und QA (10 Tasks)
- [ ] QA-01: `tests/core/test_mcp_server.py` root cause fixen und `--ignore` wieder entfernen.
- [ ] QA-02: Test-Matrix definieren (smoke, core, integration, optional eval).
- [ ] QA-03: Deterministische Testdaten-Sets fuer kritische Flows anlegen.
- [ ] QA-04: Flaky-Test-Detection (mehrfacher Lauf in CI fuer markierte Tests).
- [ ] QA-05: Coverage-Threshold pro Paket statt nur global steuern.
- [ ] QA-06: Contract-Tests fuer API Router erweitern (FastAPI TestClient).
- [ ] QA-07: Shared fixtures aufraeumen und doppelte Fixtures reduzieren.
- [ ] QA-08: Performance-Smoke-Test (kurz, reproduzierbar) in `tests/smoke` ergänzen.
- [ ] QA-09: Snapshot-Tests fuer stabile JSON-Outputs einführen.
- [ ] QA-10: Test-Laufzeiten reporten und langsame Tests markieren (Top-N Slow Tests).

## Bereich 4: CI/CD und DevOps (10 Tasks)
- [ ] CICD-01: CI Workflows in logisch getrennte Jobs aufteilen (lint, unit, integration, security).
- [ ] CICD-02: Caching fuer Pip/Node sauber versionieren (keyed by lockfiles).
- [ ] CICD-03: `pre-commit` lokal und in CI strikt angleichen.
- [ ] CICD-04: PR-Template um Pflichtsektionen erweitern (Risiko, Tests, Rollback).
- [ ] CICD-05: Branch Protection Regeln dokumentieren und konsistent durchsetzen.
- [ ] CICD-06: Nightly Workflow fuer groessere Testpakete einrichten.
- [ ] CICD-07: Release-Tagging-Konvention definieren (semver oder calver).
- [ ] CICD-08: CI-Artefakte (Reports/Logs) standardisiert publizieren.
- [ ] CICD-09: Automatisierte Workflow-Linting Checks (actionlint + policy checks) erweitern.
- [ ] CICD-10: Fehlgeschlagene CI-Läufe mit standardisiertem Incident-Template dokumentieren.

## Bereich 5: Security und Compliance (10 Tasks)
- [ ] SEC-01: Secrets-Scanning lokal + CI standardisieren (`gitleaks` oder aequivalent OSS).
- [ ] SEC-02: Dependency-Audit regelmaessig laufen lassen (pip + npm, OSS Scanner).
- [ ] SEC-03: STRIDE-Light Threat Model fuer MCP API aktualisieren.
- [ ] SEC-04: Least-Privilege fuer lokale Tokens und CI-Secrets dokumentieren.
- [ ] SEC-05: Input Validation Checkliste fuer alle API-Endpoints ergänzen.
- [ ] SEC-06: Audit-Trail Format vereinheitlichen (Zeit, Actor, Aktion, Ergebnis).
- [ ] SEC-07: Security Regression Tests fuer bekannte Fehlerfaelle anlegen.
- [ ] SEC-08: Compliance Snapshot Workflow auf Vollstaendigkeit gegen SSOT pruefen.
- [ ] SEC-09: Standardisierte Red-Team Checkliste (nur kostenlose Tools/Methoden) pflegen.
- [ ] SEC-10: Incident Response Runbook aktualisieren und 1x Drill pro Monat einplanen.

## Bereich 6: Observability und Performance (10 Tasks)
- [ ] OBS-01: Einheitliche Log-Level Strategie (`DEBUG/INFO/WARN/ERROR`) in allen Modulen.
- [ ] OBS-02: Correlation IDs in allen API- und Agent-Logs erzwingen.
- [ ] OBS-03: Metriknamen fuer Prometheus stabilisieren (Namensschema + Units).
- [ ] OBS-04: P95/P99 fuer Kern-Workflows automatisch reporten.
- [ ] OBS-05: Langsame Pfade im Orchestrator per Tracing markieren.
- [ ] OBS-06: Dashboard-Metriken um Error-Rate und Retry-Rate erweitern.
- [ ] OBS-07: Startup-Healthreport als maschinenlesbares JSON exportieren.
- [ ] OBS-08: Baseline-Vergleich alt/neu fuer Performance-Regression einführen.
- [ ] OBS-09: Log-Rotation fuer lokale Entwicklung dokumentieren und aktivieren.
- [ ] OBS-10: Alert-Schwellen fuer kritische Signale in `docs/OBSERVABILITY_SPEC.md` nachziehen.

## Bereich 7: Dashboard und API (10 Tasks)
- [ ] API-01: API Error Responses vereinheitlichen (`code`, `message`, `details`).
- [ ] API-02: Eingabevalidierung aller Router auf konsistente HTTP-Status pruefen.
- [ ] API-03: `/system/logs` robust gegen fehlerhafte Logzeilen absichern.
- [ ] API-04: API-Dokumentation fuer alle aktiven Endpoints aktualisieren.
- [ ] API-05: Metrik-Endpunkte auf unnötige Dateizugriffe pro Request optimieren.
- [ ] API-06: Response-Zeiten fuer kritische Dashboard-Endpunkte benchmarken.
- [ ] API-07: Health/Readiness Endpoints klar trennen (`/healthz`, `/readyz`).
- [ ] API-08: API Contract Tests (Schemathesis) fuer neue Endpunkte verpflichtend machen.
- [ ] API-09: Paging/Limitierung fuer potenziell grosse Responses einführen.
- [ ] API-10: Fehler im Frontend besser sichtbar machen (konsistente Alert-Payloads).

## Bereich 8: Dokumentation und Developer Experience (10 Tasks)
- [ ] DX-01: `docs/TASKS.md` als SSOT fuer operative Tasks in `README.md` verlinken.
- [ ] DX-02: Quickstart fuer Windows/Linux angleichen (gleiche Schritte, gleiche Begriffe).
- [ ] DX-03: `docs/AZURE_OPENAI_SETUP.md` um neue Helper-Skripte erweitern.
- [ ] DX-04: Contribution Guide fuer neue Agentenmodule ergänzen.
- [ ] DX-05: Definition of Done fuer Code-Changes standardisieren.
- [ ] DX-06: Troubleshooting-Index nach Symptomen strukturieren.
- [ ] DX-07: Lokales Developer-Onboarding als 15-Minuten-Flow dokumentieren.
- [ ] DX-08: Namenskonventionen fuer Dateien, Workflows und Reports vereinheitlichen.
- [ ] DX-09: Changelog-Prozess fuer technische und operative Aenderungen einführen.
- [ ] DX-10: Monatliche Dokumentationspflege als wiederkehrende Aufgabe planen.

## Priorisierte Startreihenfolge (empfohlen)
1. QA-01
2. MT-004 equivalent: CICD-03 + DX-03
3. OBS-02
4. AGENT-01
5. SEC-01

## Notiz
- Alle oben genannten Tasks sind mit kostenlosen Mitteln umsetzbar.
- Wenn ein Task spaeter kostenpflichtige Services erfordert, muss er vor Umsetzung in eine separate "Paid Track"-Liste verschoben werden.
