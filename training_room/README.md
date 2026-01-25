# 🧪 Vo3lk3r Trainingsraum (Training Room)

Der Trainingsraum ist eine dedizierte Umgebung für die Simulation, Evaluierung und Optimierung von Vo3lk3r-Agenten und Schwarm-Intelligenz. Er nutzt die **Phase 52 (Sandbox Prime)** und **Phase 53 (Mainnet Simulation)** Engines, um komplexe Szenarien ohne Risiko für das Hauptsystem zu testen.

## 📁 Struktur

- `scenarios/`: JSON-Definitionen für Trainings-Szenarien.
- `reports/`: Detaillierte Berichte über abgeschlossene Trainings-Sessions.
- `manager.py`: Der Kern-Orchestrator für den Trainingsraum.
- `run.py`: CLI-Tool zum Starten von Trainings-Sessions.

## 🚀 Benutzung

### Szenarien auflisten
```bash
python training_room/run.py --list
```

### Ein Szenario starten
```bash
python training_room/run.py baseline_alignment
```

## 📝 Neue Szenarien erstellen

Erstellen Sie eine neue `.json` Datei im Ordner `scenarios/` mit folgendem Format:

```json
{
  "goal": "Beschreibung des Trainingsziels",
  "agents": ["AgentName1", "AgentName2"],
  "config": {
    "complexity": "medium",
    "sandbox_mode": "strict"
  }
}
```

## 🔍 Analyse der Ergebnisse

Nach jedem Lauf wird ein Bericht im Ordner `reports/` gespeichert. Dieser enthält:
- Status des Laufs
- Token-Verbrauch
- Dauer der Simulation
- Detaillierte Outputs der beteiligten Engines (Sandbox, Evolution, Ethics)
