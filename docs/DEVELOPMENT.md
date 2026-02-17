# 🛠️ VO3LK3R Development & Optimization Guide

This guide lists recommended **free and open-source tools** to optimize your workflow and system observability.

## 🚀 Recommended CLI Tools

These tools are highly recommended for a productive terminal experience:

| Tool | Purpose | Installation (Windows) |
| :--- | :--- | :--- |
| **[Just](https://github.com/casey/just)** | Command runner (replaces complex scripts) | `scoop install just` or `choco install just` |
| **[Ruff](https://github.com/astral-sh/ruff)** | Ultra-fast Python linter & formatter | `pip install ruff` (Included in requirements.txt) |
| **[LazyGit](https://github.com/jesseduffield/lazygit)** | TUI for Git (visualize commits/branches) | `scoop install lazygit` |
| **[LazyDocker](https://github.com/jesseduffield/lazydocker)** | TUI for Docker (manage containers/logs) | `scoop install lazydocker` |
| **[GH CLI](https://cli.github.com/)** | GitHub from the command line | `scoop install gh` |

## 📊 Observability (Free & Local)

The system is pre-configured for local monitoring via Docker:

1. **Prometheus**: Metrics collection.
2. **Grafana**: Visual dashboards (pre-configured at `http://localhost:3000`).
   - Default login: `admin` / `admin`.
3. **Jaeger**: Distributed tracing for agent workflows.

### How to start:
```powershell
just up
```

## 🧹 Code Quality & CI

We use the following tools to maintain high code quality:

- **Pre-Commit Hooks**: Automatically run checks before every commit.
  - Install: `pre-commit install`
  - Run manually: `just quality`
- **MyPy**: Static type checking for Python.
  - Run: `just types`
- **Ruff**: Replaces Flake8, Isort, and Black with a single, faster tool.

## 💾 Caching Strategy

To reduce LLM costs and latency, the system uses multi-layer caching:

- **LLM Cache**: Persistent storage for identical prompt results.
- **Semantic Cache**: Uses vector embeddings to find "similar" previous results.
- **Hash Cache**: Prevents reprocessing of unchanged files.

**Clear Caches**:
```powershell
just clear-cache
```

## 🛠️ MCP Server Extensions

The **MCP Server** (`src/mcp_server.py`) has been extended with diagnostic tools:

- `run_system_command`: Execute authorized system commands (doctor, verify, audit).
- `get_system_integrity`: Run a full health check.

Use these tools directly from your LLM agent or IDE to diagnose issues autonomously.
