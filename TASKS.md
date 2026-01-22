# Projekt-Taskliste: vo3lkr-setup-check

Diese Datei enthält die aktuelle Aufgabenplanung für das Projekt.
Stand: 22.01.2026

| ID | Aufgabe | Prio | Rolle | Zeitraum | Beschreibung | Erfolgskriterien | Abhängigkeiten | Status | Aufwand | Notizen |
|----|---------|------|-------|----------|--------------|------------------|----------------|--------|---------|---------|
| **TEST-01** | **Reparatur Test-Suite** | Hoch | QA Lead | 22.01.26 - 24.01.26 | Behebung der Import-Fehler in `broken_tests` (src.automation, eval) und Re-Integration in den Main-Build. | Alle 19 Tests aus `broken_tests` laufen erfolgreich durch. | Keine | Erledigt | 12h | Kritisch für Stabilität. |
| **AGENT-01** | **Core-Logik Agenten** | Hoch | Senior Dev | 25.01.26 - 29.01.26 | Ersetzen der Mock-Implementierungen in `implementations.py` durch reale Business-Logik für Legal, Finance, Tech. | Agenten liefern dynamische Antworten basierend auf Input-Daten. | TEST-01 | Erledigt | 20h | API-Keys vorbereiten. |
| **MCP-01** | **MCP Server Härtung** | Mittel | Backend Dev | 30.01.26 - 01.02.26 | Erweiterung von `mcp_server.py` um robustes Error-Handling, Input-Validierung und Logging. | Server stürzt bei ungültigen Inputs nicht ab; korrekte Fehlercodes. | AGENT-01 | Erledigt | 8h | FastMCP Doku prüfen. |
| **CI-01** | **CI/CD Pipeline** | Mittel | DevOps | 23.01.26 - 24.01.26 | Einrichtung von GitHub Actions für automatische Tests und Linting bei Push/PR. | Pipeline läuft grün bei Valid-Push; blockiert bei Fehlern. | TEST-01 | Erledigt | 6h | Nutzung von `uv` prüfen. |
| **CONF-01** | **Env-Validierung** | Mittel | Dev | 24.01.26 - 25.01.26 | Einführung von `pydantic-settings` zur strengen Validierung von Umgebungsvariablen beim Start. | App startet nicht bei fehlenden Variablen; klare Fehlermeldung. | Keine | Erledigt | 4h | `pyproject.toml` anpassen. |
| **DOC-01** | **Architektur-Doku** | Niedrig | Architekt | 02.02.26 - 03.02.26 | Aktualisierung von README.md und Erstellung von ARCHITECTURE.md (Diagramme, Datenfluss). | Doku deckt Agenten-Routing und MCP-Schnittstellen ab. | AGENT-01 | Erledigt | 6h | Mermaid.js nutzen. |
| **SEC-01** | **Security Audit** | Hoch | SecOps | 26.01.26 - 27.01.26 | Überprüfung der Dependencies (PyYAML, etc.) und Code-Scan auf Secrets/Injection. | Bericht erstellt; kritische Lücken geschlossen. | CI-01 | Erledigt | 8h | `bandit` oder `safety` nutzen. |
| **LOG-01** | **Structured Logging** | Mittel | Dev | 28.01.26 - 29.01.26 | Umstellung von Print/Simple-Log auf JSON-basiertes Logging (structlog) für bessere Analyse. | Logs sind maschinenlesbar und enthalten Trace-IDs. | Keine | Erledigt | 6h | Format standardisieren. |
| **PERF-01** | **Governor Profiling** | Niedrig | Dev | 04.02.26 - 05.02.26 | Performance-Analyse des `MetaGovernor` Routings bei hoher Last. | Identifikation von Bottlenecks; Report liegt vor. | AGENT-01 | Erledigt | 8h | Python Profiler nutzen. |
| **DEPLOY-01** | **Docker Setup** | Mittel | DevOps | 01.02.26 - 02.02.26 | Erstellung eines optimierten Dockerfiles für den MCP-Server und die Agenten. | Image baut erfolgreich (<500MB); Container startet korrekt. | CONF-01 | Erledigt | 6h | Multi-stage Build. |

## Detail-Beschreibung der Top-Prioritäten

### TEST-01: Reparatur der Test-Suite
Aktuell befinden sich 19 Tests im Ordner `broken_tests`, da Module wie `src.automation` und `eval` nicht korrekt importiert werden können. Dies muss priorisiert behoben werden, um Regressionen bei der Weiterentwicklung zu vermeiden.
**Maßnahme**: Python-Pfad in Tests korrigieren, fehlende `__init__.py` prüfen, Mocking-Strategie für externe Abhängigkeiten verbessern.

### AGENT-01: Implementierung Core-Logik
Die Datei `src/agents/implementations.py` enthält derzeit nur Stubs, die statische Werte zurückgeben ("Standard legal review passed (Mock)"). Für den produktiven Einsatz müssen hier echte Logiken oder API-Calls (z.B. zu externen LLMs oder Datenbanken) implementiert werden.
