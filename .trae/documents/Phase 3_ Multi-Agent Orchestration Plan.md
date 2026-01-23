Basierend auf der Analyse des `AgentOrchestrator` (`src/agent_orchestrator.py`) und der Roadmap in `AGENTS.md` habe ich einen Plan für die Implementierung der **Phase 3: Multi-Agent Orchestration** erstellt.

Das aktuelle `AgentOrchestrator`-Modul unterstützt bereits Dependency-Resolution (Topological Sort) und Shared State. Die Ausführung ist jedoch sequenziell implementiert (`await node.agent.run`), obwohl `asyncio` verwendet wird. Der Schlüssel zur Parallelisierung liegt in der Nutzung von `asyncio.gather` für unabhängige Agenten-Batches.

### 📋 Phase 3 Execution Plan: Multi-Agent Parallelization

**Ziel**: Gleichzeitige Ausführung unabhängiger Agenten (z.B. Compliance Check und Content Build) zur Reduzierung der Gesamt-Laufzeit.

#### 1. Core Logic Update (`src/agent_orchestrator.py`)
*   **Parallel Execution Loop**: Ersetzen der linearen Iteration durch einen "Batch Processor".
    *   Logik: Identifiziere alle Agenten, deren Abhängigkeiten erfüllt sind (`ready_set`), und führe sie parallel via `asyncio.gather` aus.
    *   Wiederhole dies, bis alle Agenten abgearbeitet sind.
*   **Fehlerbehandlung**: Wenn ein Agent in einem parallelen Batch fehlschlägt, müssen abhängige Agenten gestoppt/übersprungen werden (Fail-Fast).

#### 2. Agent Interface Hardening (`src/agents/base.py`)
*   Sicherstellen, dass alle Agenten wirklich thread-safe / async-kompatibel sind.
*   `Agent.run()` muss eine echte `async def` Methode sein, die nicht blockiert (ggf. `run_in_executor` für CPU-bound Tasks nutzen).

#### 3. Integration & Testing
*   **Test Case**: Erstellen eines Testszenarios mit 4 Dummy-Agenten:
    *   `A` (Start)
    *   `B` (Depends on A)
    *   `C` (Depends on A)
    *   `D` (Depends on B & C)
    *   Ziel: `B` und `C` müssen parallel laufen.
*   **Performance Benchmark**: Messen der Laufzeit vor und nach der Änderung.

#### 4. Rollout
*   Aktualisieren von `vo3lkr.ps1` (falls notwendig), um den neuen asynchronen Entrypoint korrekt aufzurufen.
*   Updates in `AGENTS.md` zur Dokumentation der neuen Architektur.

### 🛑 Risiko-Bewertung
*   **Race Conditions**: Wenn `B` und `C` gleichzeitig auf denselben State/Datei schreiben.
    *   *Mitigation*: Shared State Manager nutzt bereits Locks? (Zu prüfen). Dateizugriffe müssen strikt getrennt sein (unterschiedliche Output-Files).

Soll ich diesen Plan so umsetzen? Der Fokus liegt zuerst auf dem Refactoring von `run_workflow` in `src/agent_orchestrator.py`.
