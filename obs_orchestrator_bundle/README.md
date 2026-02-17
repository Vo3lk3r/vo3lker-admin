VO3LK3R — Orchestrator+Scheduler Observability Bundle (8502)

ZIEL
- Orchestrator liefert Prometheus Metrics auf Port 8502: /metrics
- Scheduler bekommt eigene Prometheus Counters/Gauges/Histograms
- Prometheus scrape-config enthält Orchestrator + Dashboard Backend

INHALT
- patches/01_orchestrator_metrics_8502.patch
- patches/02_scheduler_metrics.patch
- snippets/prometheus_yml.snippet
- snippets/docker_compose_yml.snippet
- snippets/env_schema_merge.snippet
- README.md

ANWENDEN
1) Patches:
   git apply patches/01_orchestrator_metrics_8502.patch
   git apply patches/02_scheduler_metrics.patch   (nur wenn src/scheduler.py existiert)

2) Env:
   VO3LK3R_ORCHESTRATOR_METRICS_ENABLED=1
   VO3LK3R_ORCHESTRATOR_METRICS_PORT=8502

3) Docker/Prometheus:
   - compose snippet mergen
   - prometheus.yml snippet mergen

TEST
- Orchestrator starten
- http://localhost:8502/metrics
- Prometheus Targets: vo3lkr_orchestrator UP
