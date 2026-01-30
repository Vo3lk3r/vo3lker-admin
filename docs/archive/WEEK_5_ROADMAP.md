# 🚀 Week 5 Roadmap: TaskGroups & Observability

## Übersicht

Nach den erfolgreichen Remediations (Week 1-3) und Performance-Optimierungen (Week 4) fokussieren wir uns jetzt auf:
1. **Strukturiertes Async** (TaskGroups statt fire-and-forget)
2. **Observability** (OpenTelemetry Full Coverage)

---

## Sprint 1: TaskGroup Migration (Python 3.11+)

### Problem
Aktuell: `asyncio.create_task()` + `atexit` Cleanup
- "Task was destroyed but it is pending!" Warnungen
- Keine Garantie, dass Tasks sauber cancelled werden
- Exceptions in Tasks gehen verloren

### Lösung: asyncio.TaskGroup (Python 3.11+)

#### 1.1 Python Version prüfen
```python
# Minimum: Python 3.11
import sys
assert sys.version_info >= (3, 11), "TaskGroups require Python 3.11+"
```

#### 1.2 AgentOrchestrator Refactoring
**Datei**: `src/agent_orchestrator.py`

```python
async def run_workflow(self, ...):
    async with asyncio.TaskGroup() as tg:
        # Alle Agent-Tasks in der Group
        for agent_def in sorted_agents:
            tg.create_task(self._run_agent(agent_def))

    # Wenn wir hier ankommen: Alle Tasks sind fertig ODER cancelled
    # Exceptions werden automatisch propagiert
```

**Vorteil**:
- Wenn ein Agent crasht → Alle anderen werden cancelled
- Keine orphaned tasks
- Cleaner Error Handling

#### 1.3 Redis Pub/Sub Listener
**Datei**: `src/shared_state.py`

```python
async def _start_redis_listener(self):
    async with asyncio.TaskGroup() as tg:
        tg.create_task(self._listen_for_updates())
        tg.create_task(self._heartbeat_task())
```

#### 1.4 Entferne atexit Cleanup
**Datei**: `src/agents/hot_swap_engine.py`

```python
# ❌ DELETE
atexit.register(lambda: asyncio.run(cleanup_all_pending_tasks()))

# ✅ TaskGroups machen das automatisch
```

**Effort**: 4-6 Stunden
**Files**: 3-4 Dateien
**Tests**: Bestehende Tests sollten passen

---

## Sprint 2: OpenTelemetry Full Instrumentation

### Ziel
Vollständige Trace-Coverage für:
- Alle async Funktionen (Agent-Calls, State-Updates)
- Redis-Operationen
- OmegaInterlock-Checks

### 2.1 Auto-Instrumentation Setup
```python
# src/tracing.py (erweitern)
from opentelemetry.instrumentation.redis import RedisInstrumentor
from opentelemetry.instrumentation.asyncio import AsyncioInstrumentor

RedisInstrumentor().instrument()
AsyncioInstrumentor().instrument()
```

### 2.2 Custom Spans für Business Logic
```python
# In AgentOrchestrator.run_workflow
with tracer.start_as_current_span("workflow.execute") as span:
    span.set_attribute("workflow.agent_count", len(agents))
    span.set_attribute("workflow.name", workflow_name)

    # Nested Spans pro Agent
    for agent in agents:
        with tracer.start_as_current_span(f"agent.{agent.name}") as agent_span:
            result = await self._run_agent(agent)
            agent_span.set_attribute("agent.result", result.status)
```

### 2.3 Jaeger Setup (Docker)
```yaml
# docker-compose.yml (bereits da, nur aktivieren)
services:
  jaeger:
    image: jaegertracing/all-in-one:latest
    ports:
      - "16686:16686"  # Web UI
      - "4318:4318"    # OTLP HTTP
```

**Zugriff**: http://localhost:16686

**Effort**: 3-4 Stunden
**Benefit**: Visuelle Flame-Graphs aller Operations

---

## Sprint 3: Dependency Injection Container (Optional)

### Problem
- Manuelle Singleton-Verwaltung komplex
- `reset_*_singleton()` Hacks für Tests
- Circular Dependency Risks

### Lösung: `dependency-injector`

```python
# src/container.py (neu)
from dependency_injector import containers, providers

class AppContainer(containers.DeclarativeContainer):
    config = providers.Configuration()

    omega_interlock = providers.Singleton(OmegaInterlock)
    eval_mesh = providers.Singleton(EvaluationMesh)
    shared_state = providers.Singleton(
        SharedStateManager,
        backend=providers.Singleton(RedisBackend, redis_url=config.redis_url)
    )

    orchestrator = providers.Factory(
        AgentOrchestrator,
        omega_interlock=omega_interlock,
        eval_mesh=eval_mesh,
        state=shared_state
    )
```

**In Tests**:
```python
@pytest.fixture
def app():
    container = AppContainer()
    container.config.from_dict(test_config)
    yield container
    container.shutdown_resources()  # Auto-cleanup!
```

**Effort**: 6-8 Stunden (größeres Refactoring)
**Benefit**: Saubere Architektur, einfaches Testing

---

## Success Criteria

| Metric | Before | After |
|--------|--------|-------|
| Orphaned Task Warnings | ~5/run | 0 |
| Observable Spans | ~10% | 95% |
| DI Container | ❌ | ✅ |
| Test Cleanup Time | 2-3s | <0.5s |

---

## Zeitplan

- **Week 5 Day 1-2**: TaskGroup Migration
- **Week 5 Day 3**: OpenTelemetry Setup
- **Week 5 Day 4-5**: Testing & Jaeger Integration
- **(Optional) Week 6**: DI Container

---

## Nächster Schritt

Soll ich mit **Sprint 1 (TaskGroups)** starten?

**Vorbedingung**: Python 3.11+ installiert
```powershell
.\.venv\Scripts\python.exe --version
```
