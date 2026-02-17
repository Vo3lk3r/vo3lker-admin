## RUNNER SUBSYSTEM — Trusted Execution Engine

### Zweck
Der Runner ist die kontrollierte Ausführungsschicht für alle Automations- und Agentenaktionen.

Er stellt sicher:
- sichere Ausführung
- vollständige Nachvollziehbarkeit
- Risiko-Kontrolle
- stabile Autonomie

### Struktur
Pfad: `C:\Users\volke\Vo3lk3r\Runner`

Komponenten:
- config/
- INSTALL/
- INTEGRATION/
- logs/
- queue/
- state/
- tools/
- 00_START_HERE.md
- run_runner.bat

### Rolle
Execution Gate für Codex, lokale KI, Automationsjobs und Infrastruktur Tasks.

### Integration
- Automation Engine → schreibt Jobs
- Decision Engine → priorisiert
- Observability → liest Logs
- Safety Layer → Gate Control

### Betriebsmodus
Autonomous Safe Mode (Allowlist, Logging, Stop, Gate Freigaben)

### Aktivierung
- `run_runner.bat`
- optional: Windows Autostart

### Abhängigkeiten
Python, Docker, Dateirechte

### Risiken
Queue Drift, Log Wachstum, Fehlkonfiguration

### Mitigation
Queue Review, Log Rotation, Config Versionierung

### Priorität
HIGH

### Owner
VO3LK3R Core

### Status
ACTIVE
