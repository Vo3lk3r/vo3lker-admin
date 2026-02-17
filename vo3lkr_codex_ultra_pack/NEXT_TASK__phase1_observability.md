# TASK — Phase 1: Observability Fix (metrics/health) (v1)

## A) Kurzfassung (einfach)
Wir machen das System sichtbar: statt Prometheus den HTML-Endpunkt (8501) scrapen zu lassen, bekommt der Orchestrator echte Health- und Metrics-Endpunkte.
Dadurch werden Telemetrie und Alerts zuverlässig. Danach kann Autopilot sicherer laufen.

## B) Ziel(e)
- [ ] /healthz Endpoint bereitstellen (200 OK, minimaler Status)
- [ ] /metrics Endpoint bereitstellen (Prometheus Format)
- [ ] prometheus.yml + ggf. docker-compose.monitoring.yml anpassen
- [ ] Risiko: keine Secrets in Logs/Metrics

## C) Scope (In/Out)
**In Scope**
- Orchestrator-Service/Script (z.B. scripts/ecosystem_governor.py oder src/*)
- Prometheus Config
- Minimal Alerts
**Out of Scope**
- Vollständige Dashboard-Grafana-UX
- Große Refactors

## D) Kontext / Ist-Zustand (SCAN)
- Prometheus scrapt derzeit HTML-Endpunkt (8501) → unzuverlässig.
- /metrics fehlt.

## E) Plan (PLAN)
1) Finde Orchestrator Entry Point + Webserver (falls vorhanden).
2) Implementiere /healthz + /metrics minimal.
3) Passe prometheus.yml an (job + targets).
4) Smoke-Test: curl health/metrics.
5) Dokumentiere in reports/ + Changelog.

## F) Risiken (vorher)
- Risiko: Metrics leaken sensible Daten.
  - Impact: hoch
  - Mitigation: nur counters/gauges ohne Payloads; Redaction; allowlist.

## G) QA-Gates (VALIDATE)
- [ ] G1 Build/Import ok
- [ ] G2 Smoke: curl /healthz und /metrics
- [ ] G3 Prometheus scrape status ok
- [ ] G4 Security check (no secrets)
- [ ] G5 Docs/Changelog

## H) DoD (Definition of Done)
- [ ] endpoints funktionieren
- [ ] Prometheus config aktualisiert
- [ ] Report + Changelog

## I) Umsetzung (EXECUTE)
<von Codex ausfüllen>

## J) Ergebnisse (LOG)
### Changelog
- Added:
- Changed:
- Fixed:
- Risks:
- Next:

### Dateien geändert/neu
- ...

### Nächste Schritte (Top 5)
1) ...
2) ...
3) ...
4) ...
5) ...
