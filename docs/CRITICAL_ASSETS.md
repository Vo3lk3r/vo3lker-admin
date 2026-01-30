# Kritische Assets Inventar

Dieses Dokument definiert die für den Betrieb und die Wiederherstellung von VO3LKR notwendigen Daten und Konfigurationen.

## 1. Primäre Daten (Muss gesichert werden)

Diese Daten sind einzigartig und können nicht generiert werden.

| Pfad | Beschreibung | RPO (Datenverlust) | Priorität |
|------|--------------|-------------------|-----------|
| `01_SYSTEM/cases/` | Fallakten und Falldaten | 1 Stunde | **HOCH** |
| `01_SYSTEM/registers/` | SSOT (Single Source of Truth) CSV-Datenbanken | 1 Stunde | **HOCH** |
| `01_SYSTEM/config/` | Laufzeitkonfigurationen (z.B. `autopilot.json`) | 24 Stunden | MITTEL |
| `.env` | Umgebungsvariablen und Secrets | 0 (Sofort bei Änderung) | **HOCH** |

## 2. Systemkonfiguration & Code (Sollte gesichert werden)

Diese Daten können prinzipiell aus dem Git-Repository wiederhergestellt werden, lokale Änderungen gehen jedoch verloren.

| Pfad | Beschreibung | RPO | Priorität |
|------|--------------|-----|-----------|
| `src/` | Quellcode und Agent-Logik | 24 Stunden | MITTEL |
| `docs/` | Dokumentation und Runbooks | 24 Stunden | NIEDRIG |
| `01_SYSTEM/schemas/` | JSON Schemas für Validierung | 24 Stunden | MITTEL |
| `01_SYSTEM/base/` | Konfigurationstemplates | 24 Stunden | NIEDRIG |

## 3. Generierte Daten (Optional / Reproduzierbar)

Diese Daten können durch erneutes Ausführen der Pipeline generiert werden. Backup ist optional zur Zeitersparnis.

| Pfad | Beschreibung | Strategie |
|------|--------------|-----------|
| `output/` | Generierte Reports und Artefakte | Ausschluss (oder Kurzzeit-Archiv) |
| `eval_results/` | Ergebnisse der Evaluation-Runs | Ausschluss (da reproduzierbar) |
| `__pycache__/` | Python Bytecode | **Ausschluss** |
| `.venv/` | Virtual Environment | **Ausschluss** (Neuinstallation) |

## 4. Wiederherstellungs-Abhängigkeiten

Um das System wiederherzustellen, werden folgende externe Komponenten benötigt:

*   **Python 3.10+**: Runtime Environment
*   **PowerShell 7+**: Orchestrierung
*   **Git**: Versionskontrolle
*   **Azure OpenAI API Key**: Für Semantic Evaluation (in `.env`)
