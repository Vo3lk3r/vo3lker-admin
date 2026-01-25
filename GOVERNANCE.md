# vo3lkr Performance Governance

Dieses Dokument beschreibt die Performance-Standards, Schwellenwerte und den Prozess zur Behebung von Governance-Verletzungen im vo3lkr-System.

## 📊 Performance Standards

Um die Effizienz der Agent-Pipeline zu gewährleisten, wurden folgende Grenzwerte (Thresholds) definiert:

| Metrik | Warnschwelle | Zielwert | Beschreibung |
| :--- | :--- | :--- | :--- |
| **Verify Runtime** | > 15.0s (CI) | < 10.0s (Local) | Gesamtdauer des Setup-Checks. |
| **Hashing Ratio** | > 5.0% | < 2.0% | Anteil der Dateihashing-Zeit an der Gesamtzeit. |
| **Cache Hit Rate** | < 80.0% | > 95.0% | Effizienz des Datei-Caches. |
| **Trend Slope** | > 0.1s / Run | < 0.0s | Schleichende Verschlechterung der Performance. |

## 🚩 Governance Trigger

Das System überwacht diese Metriken bei jedem Run (CI und lokal). Bei Verletzungen werden folgende Trigger ausgelöst:

1.  **HASHING_RATIO_HIGH**: Dateihashing ist zu teuer.
    - *Maßnahme*: `.vo3lkr_ignore` prüfen, unnötige Ordner (z.B. `node_modules`, `.git`) ausschließen.
2.  **CACHE_HIT_RATE_LOW**: Der Cache arbeitet ineffizient.
    - *Maßnahme*: Stabilität der Datei-Metadaten prüfen, Cache-Key Logik in `src/hashing.py` validieren.
3.  **P95_REGRESSION**: Die aktuelle Laufzeit liegt > 50% über dem gleitenden Durchschnitt.
    - *Maßnahme*: Kürzliche Code-Änderungen auf ineffiziente Loops oder blockierende I/O prüfen.
4.  **PERFORMANCE_TREND_UPWARD**: Die Performance verschlechtert sich statistisch signifikant über mehrere Runs.
    - *Maßnahme*: Frühzeitige Optimierung einplanen, bevor das CI-Budget von 15s gerissen wird.

## 📈 Dashboard Interpretation

Das [Performance Dashboard](output/performance_dashboard.html) visualisiert die Trends:

- **Trend-Linie**: Eine gestrichelte Linie zeigt die statistische Vorhersage basierend auf der linearen Regression.
- **Budget-Linien**: Rote Linien markieren die CI-Grenzwerte, grüne Linien die lokalen Zielwerte.
- **Violation Log**: Listet chronologisch alle vergangenen Governance-Verletzungen auf.

## 🔔 Alerting Flow

1.  **Detection**: Bei jedem Nightly-Run wird die `performance_history.json` aktualisiert.
2.  **Notification**: Bei Verletzungen sendet das System einen Alert an den definierten Slack-Webhook.
3.  **Action**: Das Team analysiert das Dashboard und leitet Optimierungsmaßnahmen ein.
