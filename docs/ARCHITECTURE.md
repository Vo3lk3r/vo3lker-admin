# Vo3lk3r Setup Check - System Architecture

## 1. System Overview

**Vo3lk3r Setup Check** (also known as the Meta Governor) is an autonomous governance and verification system designed to ensure project compliance, environment integrity, and operational readiness. It acts as a "Meta Governor" that oversees other agents and systems, ensuring they adhere to defined standards.

## 2. High-Level Architecture

The system follows a modular, agent-based architecture centered around a Model Context Protocol (MCP) server.

```mermaid
graph TD
    Client[MCP Client / User] -->|Request| MCPServer[MCP Server (FastAPI)]
    MCPServer -->|Dispatch| Orchestrator[Agent Orchestrator]
    Orchestrator -->|Delegates| Supervisor[Supervisor Agent]
    Supervisor -->|Manages| Workers[Worker Agents]
    Workers -->|Read/Write| SharedState[Shared State (In-Memory/File)]
    Workers -->|Execute| Tools[System Tools]

    subgraph "Observability Layer"
        Logs[Structlog]
        Traces[OpenTelemetry]
    end

    Workers -.-> Logs
    MCPServer -.-> Traces
```

## 3. Core Components

### 3.1 Meta Governor MCP Server (`src/mcp_server.py`)
- **Role**: The primary entry point for external interaction.
- **Protocol**: Model Context Protocol (MCP) over SSE (Server-Sent Events) or Stdio.
- **Functionality**:
    - Exposes tools and resources to MCP clients (e.g., IDEs, other agents).
    - Handles context injection (`meta_config`) for dynamic configuration.
    - Validates inputs using Pydantic models.

### 3.2 Agent System (`src/agents/`)
- **Orchestrator** (`src/agent_orchestrator.py`): Manages the lifecycle of agent workflows. It initializes the shared state and dispatches tasks to the appropriate agents.
- **Base Agent** (`src/agents/base.py`): Abstract base class defining the agent interface (lifecycle, message handling, error recovery).
- **Implementations** (`src/agents/implementations.py`): Concrete agent implementations (e.g., `SupervisorAgent`, `WorkerAgent`).
- **Supervisor Pattern**: A hierarchical structure where a Supervisor agent breaks down complex tasks and delegates them to specialized Worker agents.

### 3.3 Shared State (`src/shared_state.py`)
- **Role**: Maintains the single source of truth for the system during execution.
- **Features**:
    - Thread-safe state management.
    - Versioning of state changes.
    - Event-based notification system for state updates.

### 3.4 CLI Tools
- **Setup Check** (`src/setup_check.py`): A standalone script to verify the development environment (Python version, dependencies, config validity).
- **Compliance Snapshot** (`src/compliance_snapshot.py`): Generates a point-in-time report of system compliance.
- **Diagnostics** (`src/diagnostics.py`): Runs deep diagnostic checks on system components.

## 4. Cross-Cutting Concerns

### 4.1 Configuration
- **Centralized Config**: `src/config.py` uses `pydantic-settings` to load configuration from environment variables and `.env` files.
- **Meta Config**: `meta_governor_config.yaml` provides dynamic, runtime configuration for the Meta Governor logic.

### 4.2 Observability
- **Structured Logging**: `src/logging_config.py` configures `structlog` for JSON-formatted logs in production and pretty-printed console logs in development.
- **Tracing**: OpenTelemetry integration allows for distributed tracing, with trace IDs injected into logs for correlation.
- **Metrics**: The MCP server exposes endpoints for health and status monitoring.

### 4.3 Security
- **Input Validation**: All inputs are validated via Pydantic models.
- **Dependency Auditing**: `pip-audit` runs in CI/CD to detect vulnerable dependencies.
- **SAST**: `bandit` checks for common security issues in the codebase.

## 5. Directory Structure

```
c:/Users/volke/Vo3lk3r/02_PROJECTS/vo3lkr-setup-check/
├── dashboard/              # Metrics dashboard (Frontend/Backend)
├── docs/                   # Documentation
├── src/                    # Core Source Code
│   ├── agents/             # Agent definitions and logic
│   ├── agent_orchestrator.py
│   ├── config.py           # Pydantic configuration
│   ├── logging_config.py   # Structlog setup
│   ├── mcp_server.py       # MCP Server implementation
│   ├── setup_check.py      # Environment verification tool
│   └── shared_state.py     # State management
├── tests/                  # Pytest suite
├── tools/                  # Utility scripts
├── meta_governor_config.yaml # Runtime configuration
├── pyproject.toml          # Project metadata and dependencies
└── requirements.txt        # Production dependencies
```

## 6. Future Roadmap
- **Containerization**: Docker support for consistent deployment (Pending DEPLOY-01).
- **Advanced Metrics**: Prometheus integration for real-time monitoring.
- **Agent Memory**: Long-term memory persistence (Vector DB integration).
