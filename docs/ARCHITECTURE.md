# ARCHITECTURE.md (Facts & Data Flows)

## 1. System Overview
VO3LK3R is an autonomous governance and verification system. It utilizes a modular, agent-based architecture centered around an MCP (Model Context Protocol) server for tool exposure and a Shared State Manager for consistency.

## 2. Core Modules & Data Flow

### 2.1 Data Flow: Module → Data → Control
1.  **Orchestrator** (Control) initiates a workflow based on a DAG.
2.  **Agents** (Processing) read/write to the **SharedStateManager** (Data).
3.  **Governance Layers** (BudgetAuditor, OmegaInterlock) monitor and intercept actions based on real-time metrics.
4.  **Tracing Layer** (OpenTelemetry) captures the entire execution path.

### 2.2 Shared State Management
- **Implementation**: `src/shared_state.py`
- **Concurrency**: Thread-safe via `asyncio.Lock`.
- **Integrity**: "Write-then-Move" atomic persistence pattern.
- **Versioning**: Each state change increments a version and is stored in history.

### 2.3 Memory Architecture
- **Ephemeral**: In-memory state during execution.
- **Persistent**: ChromaDB-based RAG (Phase 14).
- **Holographic**: Hierarchical RAG with de-duplication and decay (Phases 112, 139).

## 3. Dependencies & Interfaces
- **MCP**: Primary interface for external tool calls.
- **OTLP**: Export format for distributed tracing (Phase 15).
- **Redis (Optional)**: Support for cross-repo state synchronization (Phase 104+).

## 4. State/Locks/Concurrency Rules
- **Exclusive Access**: Only one agent can write to a specific state key at a time.
- **Stale Lock Detection**: PIDs are checked to clean up orphaned lock files.
- **Atomic Rollback**: If a workflow fails, the state can be rolled back to the last valid checkpoint.
