# Task Dashboard

Eine Fullstack-Anwendung zur Verwaltung von Tasks.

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
3. Starten Sie den Server:
   ```bash
   uvicorn dashboard.backend.main:app --reload
   ```
   Der Server läuft unter `http://localhost:8000`.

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
