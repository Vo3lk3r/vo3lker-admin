## RUNNER SUBSYSTEM — Trusted Execution Engine

### Zweck
Der Runner stellt eine kontrollierte Ausführungsumgebung bereit, in der Automations-Tasks sicher, reproduzierbar und mit Risiko-Kontrolle laufen.

Er dient als zentrale Brücke zwischen:

- Agenten / Codex
- Automation Engine
- Observability
- Safety Layer

---

### Verzeichnisstruktur

Root:
C:\Users\volke\Vo3lk3r\Runner

Enthaltene Komponenten:

- config/ → Runner Konfiguration und Allowlist
- INSTALL/ → Setup und Betriebsanleitungen
- INTEGRATION/ → Integrationshinweise für Agenten
- logs/ → Laufzeitprotokolle
- queue/ → Task Warteschlange
- state/ → Status und Resultate
- tools/ → Runner Engine
- 00_START_HERE.md → Einstieg
- run_runner.bat → Startpunkt

---

### Rolle im System

Runner fungiert als Execution Gate (Ausführungsschleuse). Er sorgt dafür, dass:

- nur erlaubte Aktionen laufen
- Änderungen nachvollziehbar sind
- Automationen kontrolliert bleiben
- Risiko begrenzt wird

---

### Integration mit Kernmodulen

- **Automation Engine** → schreibt Jobs in queue/
- **Observability** → liest logs/ und state/
- **Decision Engine** → priorisiert Jobs
- **Safety Layer** → nutzt Gate-Mechanismen

---

### Betriebsmodus

**Standard:** Autonomous Safe Mode

Eigenschaften:

- Allowlist-gesteuert
- Logging aktiv
- Stop-Mechanismus vorhanden
- Gate-Freigaben möglich

---

### Aktivierungslogik

Runner wird gestartet über run_runner.bat (optional Windows Task Scheduler/Autostart).

---

### Abhängigkeiten

- Python Runtime
- Repo Zugriff
- Dateisystemrechte
- Docker (für Infrastruktur Tasks)

---

### Risiken

- Queue Drift bei falscher Jobpflege
- Logs können wachsen → Rotation nötig
- Fehlkonfiguration Allowlist kann Tasks blockieren

### Mitigation

- Regelmäßige Queue Review
- Log Monitoring
- Config Versionierung

### Priorität

- **HIGH** — kritischer Bestandteil für sichere Autonomie

### Owner

- VO3LK3R System Core

### Status

- **ACTIVE** — integriert in Operations Layer
