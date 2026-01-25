# Task Dashboard

Eine Fullstack-Anwendung zur Verwaltung von Tasks und Monitoring der [Agent-Architektur](../AGENTS.md).

## Voraussetzungen

- Python 3.7+
- Node.js & npm

## Installation & Start

### Backend

1. Navigieren Sie in das Projektverzeichnis (Root):
   ```bash
   cd C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check
   ```
2. Installieren Sie die Abhängigkeiten (via pyproject.toml):
   ```bash
   pip install -e ".[dashboard]"
   ```
3. Starten Sie den Server (vereinheitlichter Port 8001):
   ```bash
   uvicorn dashboard.backend.main:app --reload --port 8001
   ```
   Der Server läuft unter `http://localhost:8001`.

### Frontend

1. Navigieren Sie in das Frontend-Verzeichnis:
   ```bash
   cd dashboard/frontend
   ```
2. Installieren Sie die Abhängigkeiten (falls noch nicht geschehen):
   ```bash
   npm install
   ```
3. Starten Sie die Entwicklungsumgebung:
   ```bash
   npm run dev
   ```
   Die Anwendung ist unter `http://localhost:5173` erreichbar.

## Funktionen

- Tasks erstellen, bearbeiten, löschen
- Status und Priorität verwalten
- Filterung und Suche
- Responsive Design (Material UI)
- Persistente Speicherung (SQLite)
- **Live-Monitoring**: Anzeige von Agenten-Status, Logs und Traces
- **Tracing**: Integration mit OpenTelemetry Spans
- **Metriken**: Echtzeit-Visualisierung von System- und Business-Metriken

Detaillierte API-Dokumentation finden Sie unter [docs/API_REFERENCE.md](../docs/API_REFERENCE.md).

## Production Build

Das Dashboard kann auch im Production-Mode gestartet werden, wobei das Backend das Frontend ausliefert:

```powershell
# Build Frontend
cd dashboard/frontend
npm run build

# Start via Orchestrator (Backend port 8001)
cd ../..
.\vo3lkr.ps1 start-dashboard
```

## Security

Das Dashboard ist per Basic Authentication geschützt.
Standard-Credentials: `admin` / `admin`

Konfigurierbar via Environment Variables:
- `VO3LKR_DASHBOARD_USER`
- `VO3LKR_DASHBOARD_PASSWORD`
