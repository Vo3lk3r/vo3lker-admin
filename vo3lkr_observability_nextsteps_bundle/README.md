VO3LK3R — Observability / Drift Control Bundle

ZIEL
- Metrics-Pipeline stabil machen (Prometheus)
- Safe Life Pack / AUTOPILOT_OFF / Panic / Omega Interlock sichtbar machen
- Driftkontrolle: .env + schema hash snapshots nach logs/env_versions/
- Frontend: JSON-Status für Wallboard

INHALT
- patches/01_dashboard_metrics_router.patch
  -> Fertigt dashboard/backend/routers/metrics.py ab:
     - GET /api/metrics (Prometheus scrape)
     - GET /api/metrics/status (JSON)
     - instrument_workflow decorator (optional)
- scripts/env_drift_monitor.py
  -> Snapshots + optionale GZIP-Rotation (blockiert bei Panic/Omega)
- snippets/*.snippet
  -> compose/prometheus/env-schema/frontend Snippets (zum Mergen)
- README.md

ANWENDEN (sicher)
1) Patch:
   git apply patches/01_dashboard_metrics_router.patch

2) Router mounten:
   Stelle sicher, dass deine FastAPI App Router unter prefix="/api" registriert.
   Beispiel (app.py):
     from dashboard.backend.routers import metrics
     app.include_router(metrics.router, prefix="/api")

3) Prometheus:
   - scrape auf /api/metrics setzen (siehe snippet)

4) Drift Monitor:
   python scripts/env_drift_monitor.py

SICHERHEIT
- Panic/Omega blockiert Drift-Monitor Aktionen (loggt nur Event)
- AUTOPILOT_OFF verhindert Rotation/Automation-Trigger
