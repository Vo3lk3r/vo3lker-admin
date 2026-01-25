# Vo3lk3r Agent System - User Guide

This guide provides instructions on how to use the newly implemented Agent System, including the Dashboard, Tracing, and specific Agent functionalities.

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- Node.js 18+ (for Dashboard Frontend)
- Dependencies installed: `pip install -e .[dev]`

### Starting the System

#### 1. Start the Dashboard Backend
The backend provides the API for the dashboard and manages agent state.

```powershell
uvicorn dashboard.backend.main:app --reload --port 8001
```
*Access API Docs at: http://localhost:8001/docs*

#### 2. Start the Dashboard Frontend
The frontend visualizes agent status and tasks.

```powershell
cd dashboard/frontend
npm install
npm run dev
```
*Access Dashboard at: http://localhost:5173*

---

## 🤖 Working with Agents

The system currently supports the following specialized agents:

1.  **LegalNavigatorAgent**: Handles legal case analysis and deadline tracking (Source: `src/ssot_csv.py`).
2.  **FinanceAgent**: Manages budget and financial inquiries.
3.  **TechAgent**: Handles technical stack queries and deployment checks.

### Running Agents (Manual/Script)

You can run individual agents or workflows using the provided scripts or the Orchestrator.

**Example: Running a specific agent**
```python
import asyncio
from src.agents.base import AgentConfig
from src.agents.implementations import LegalNavigatorAgent

async def run():
    config = AgentConfig(name="legal_1", agent_type="legal")
    agent = LegalNavigatorAgent(config)
    result = await agent.run({"request": "Check deadlines for case 123"})
    print(result)

asyncio.run(run())
```

**Example: Using the Orchestrator**
```python
from src.agent_orchestrator import AgentOrchestrator
# ... register agents ...
result = await orchestrator.run_workflow(["agent_a", "agent_b"])
```

---

## 🧠 Memory & Context

Agents are equipped with **Long-term Memory** (Vector Store using ChromaDB).
- **Storage**: `src/memory/vector_store.py`
- **Function**: Agents automatically retrieve relevant context (documents, past interactions) based on the input query semantic similarity.
- **Configuration**: Memory is enabled by default in `AgentConfig`.

---

## 📊 Monitoring & Tracing (OPS-02)

The system uses **OpenTelemetry** for advanced monitoring.

### Console Tracing (Development)
By default (or when `use_console=True` is set in `setup_tracing`), trace data is printed to the console.

**Output Example:**
```json
{
    "name": "agent.execution",
    "context": {
        "trace_id": "...",
        "span_id": "..."
    },
    "attributes": {
        "agent.name": "legal_1",
        "agent.status": "success",
        "agent.duration": 0.45
    }
}
```

### Metrics
Key metrics tracked:
- `agent.executions`: Counter of total executions.
- `agent.duration`: Histogram of execution time.
- `agent.errors`: Counter of failed executions.

---

## 🧪 Evaluation (EVAL-02)

The semantic evaluation pipeline ensures agent responses match expected quality standards.

**Running Evaluations:**
```powershell
python eval/runner.py
```
This runs the `SemanticSimilarityEvaluator` against the dataset defined in `eval/configs/datasets.yaml`.
