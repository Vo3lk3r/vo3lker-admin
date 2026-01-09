# Observability Pack Specification

**FastAPI + 7 Monitore + 2 Dashboards**
**Zeitzone:** Europe/Berlin

## ZIEL

Baue minimale, aber belastbare Observability:
- FastAPI /metrics (Prometheus)
- 7 Monitore (Alerts) mit klaren Schwellen
- 2 Dashboards (Grafana oder GitHub-native)
- Robust gegen Metrik-/Label-Varianten: erst Metriknamen aus /metrics verifizieren, dann PromQL finalisieren

## VORAUSSETZUNGEN

- Prometheus scrapt /metrics
- /healthz existiert (200 == ok)
- Optional: cAdvisor (Container CPU/RAM), node_exporter (Host Disk)
- Kein externer Service-Zwang, keine bezahlten Tools

---

## A) Instrumentierung in FastAPI (minimal, Prometheus)

### 1) Dependency

```txt
prometheus-fastapi-instrumentator
```

### 2) App-Code (Minimalbeispiel)

```python
# app/main.py
from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPI()

@app.get("/healthz")
def healthz():
    return {"status": "ok"}

# Instrumentation + /metrics
Instrumentator().instrument(app).expose(app, endpoint="/metrics")
```

### 3) Verifikation (Pflicht)

- Starte lokal
- Öffne /metrics und notiere die echten Metric-Namen + Label-Namen
- **WICHTIG:** Weil PromQL sonst an status vs status_code / handler vs path scheitert

---

## B) 7 Monitore (mit konkreten Regeln)

**WICHTIG:** Ersetze in PromQL die Metric-/Label-Namen exakt so, wie sie wirklich in /metrics stehen.

### Monitor 1 — API Uptime (hart)

**Signal:** Service down oder hängt
**Regel:** /healthz nicht erreichbar oder != 200 für 1–2 Minuten

**PromQL (wenn up via scrape):**
```promql
up{job="fastapi"} == 0
```

---

### Monitor 2 — 5xx Error Rate

**Signal:** Echte Backend-Fehler
**Regel:** 5xx Anteil > 1% über 5 Minuten

**PromQL (Beispiel):**
```promql
sum(rate(http_requests_total{job="fastapi",status=~"5.."}[5m]))
/
sum(rate(http_requests_total{job="fastapi"}[5m]))
> 0.01
```

**Hinweis:**
- Wenn Label nicht "status" heißt: nutze `status_code` oder `code`

---

### Monitor 3 — p95 Latenz

**Signal:** Nutzer merken "langsam"
**Regel:** p95 > 0.5s über 5 Minuten

**PromQL (Histogramm-Beispiel):**
```promql
histogram_quantile(
  0.95,
  sum(rate(http_request_duration_seconds_bucket{job="fastapi"}[5m])) by (le)
) > 0.5
```

**Hinweis:**
- Falls Metric anders heißt: suche nach `*_duration_seconds_bucket` in /metrics

---

### Monitor 4 — Traffic-Einbruch (Anomalie)

**Signal:** Reverse Proxy/DNS/Client/Deploy kaputt
**Regel (minimal, robust):** Requests/min < 1/min ODER < 10% vom 1h-Mittel

**PromQL Variante 1 (absolut):**
```promql
sum(rate(http_requests_total{job="fastapi"}[5m])) < 0.016
```

**PromQL Variante 2 (relativ, wenn genügend Traffic):**
```promql
sum(rate(http_requests_total{job="fastapi"}[5m]))
<
0.10 * sum(rate(http_requests_total{job="fastapi"}[1h]))
```

---

### Monitor 5 — CPU/RAM Sättigung (Container)

**Signal:** Drohende Timeouts/Crash
**Regel:** CPU > 85% ODER RAM > 90% für 10 Minuten
**Quelle:** cAdvisor/Container-Metriken

**Beispiel-Konzept (Metriken je nach Setup anpassen):**

**CPU:**
```promql
rate(container_cpu_usage_seconds_total{container="fastapi"}[5m])
> 0.85 * <cpu_limit_cores>
```

**RAM:**
```promql
container_memory_working_set_bytes{container="fastapi"}
/
container_spec_memory_limit_bytes{container="fastapi"}
> 0.90
```

---

### Monitor 6 — Disk < 10% frei

**Signal:** Write failed / DB/Uploads brechen
**Regel:** < 10% frei
**Quelle:** node_exporter (Host) oder Volume-Metriken

**Beispiel Host:**
```promql
(node_filesystem_avail_bytes{mountpoint="/"}
/
node_filesystem_size_bytes{mountpoint="/"})
< 0.10
```

---

### Monitor 7 — CI/Workflows Watchdog (GitHub)

**Signal:** Du commitest, aber CI stirbt unbemerkt
**Regeln:**
- Last successful run on main > 24h ODER
- New commits on main without green CI run > 60min

**Umsetzung minimal (ohne Prometheus):**
- GitHub Action "watchdog" scheduled alle 30–60 Minuten
- Prüft per GitHub API:
  - Timestamp letzter success (workflow/run)
  - Timestamp letzter commit auf main
- Meldung per:
  - Issue Update (empfohlen) oder Workflow Summary
  - Optional Telegram (nur wenn gewünscht)

---

## C) 2 Dashboards (Panels)

### Dashboard 1 — FastAPI Ops-Cockpit (Grafana)

**Pflicht-Panels:**
- Uptime (up)
- Requests/s + Top Endpoints (nach handler/path)
- p95/p99 Latenz
- 4xx/5xx Rate
- CPU/RAM (Container)
- Restarts (Container)
- Deploy Version (Label/Env: APP_VERSION als Label oder Gauge)

---

### Dashboard 2 — Delivery-Cockpit (CI/Workflows)

**Variante A (schnell): GitHub Actions als Dashboard**
- Last green on main
- Failing workflows
- Duration trend
- Commits without green

**Variante B (Grafana integriert): GitHub Exporter → Prometheus → Grafana**
- Lohnt sich, wenn alles in einem Cockpit sein soll

---

## D) Implementierungsreihenfolge

Damit es sofort nutzbar ist:

1. `/metrics` live + Scrape in Prometheus
2. 3 harte Alerts zuerst: Uptime, 5xx, p95
3. Traffic-Drop + CPU/RAM + Disk
4. CI Watchdog (Issue-basierter Alarm)
5. Dashboards (Ops dann Delivery)

---

## E) Akzeptanzkriterien (Definition "fertig")

- [ ] `/metrics` liefert Metriken; Prometheus scrape ok
- [ ] Alerts 1–3 feuern korrekt bei Simulation (Service stoppen / 5xx erzwingen / Sleep endpoint)
- [ ] Nightly/Watchdog erzeugt mindestens 1 Status-Update (Issue oder Summary)
- [ ] Dashboard 1 zeigt alle Pflicht-Panels mit Daten

---

## Referenzen

- prometheus-fastapi-instrumentator: [GitHub](https://github.com/trallnag/prometheus-fastapi-instrumentator)
- Prometheus best practices: [Docs](https://prometheus.io/docs/practices/naming/)
- Grafana dashboards: [Library](https://grafana.com/grafana/dashboards/)
