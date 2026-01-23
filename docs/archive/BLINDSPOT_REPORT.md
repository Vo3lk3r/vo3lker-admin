# Vo3lk3r Blindspot Scan Report
**Date:** 2026-01-22
**Status:** ⚠️ WARNUNG

## 1. Project Structure Analysis

### 📂 Root Directory Clutter
**Status:** WARNUNG
**Observation:** The root directory contains 50+ Markdown files (`PHASE_*`, `SPRINT_*`, `STATUS_*`) and multiple patch files.
**Impact:** High cognitive load, difficult navigation.
**Recommendation:**
- Move project management docs to `docs/plans/` or `docs/history/`.
- Move patches to `patches/`.

### 🗑️ Orphaned/Legacy Components
**Status:** WARNUNG
**Observation:**
- `VO3LK3R_EVALPACK_workflows_v2/`
- `VO3LK3R_EVALPACK_workflows_v2_1/`
**Impact:** Confusing codebase, potential for using outdated logic. These appear to be legacy versions of the `eval/` module.
**Recommendation:** Verify usage and delete (archive to `backups/` if unsure).

### 🧩 Redundant Scripts
**Status:** OK (Low Priority)
**Observation:** `backup.ps1` and `check.ps1` exist alongside `vo3lkr.ps1`.
**Recommendation:** Consolidate into `vo3lkr.ps1` if functionality overlaps.

## 2. Configuration & Dependencies

### 💥 Dependency Fragmentation
**Status:** FEHLER
**Observation:** `pyproject.toml` is NOT the Single Source of Truth for dependencies.
- **Base:** `structlog`, `pydantic`, `opentelemetry` (in `pyproject.toml`)
- **Eval:** `pandas`, `numpy`, `azure-ai-evaluation` (in `eval/requirements_eval.txt`)
- **Dashboard:** `fastapi`, `uvicorn`, `sqlalchemy` (in `dashboard/backend/requirements.txt`)
- **MCP:** `mcp` (required by `src/mcp_server.py` but listed NOWHERE)
**Impact:** `pip install .` results in a partially broken environment. `src/mcp_server.py` fails to import.
**Recommendation:**
- Migrate all dependencies to `pyproject.toml` using `project.optional-dependencies`.
  ```toml
  [project.optional-dependencies]
  eval = ["pandas", "numpy", "azure-ai-evaluation"]
  dashboard = ["fastapi", "uvicorn", "sqlalchemy"]
  mcp = ["mcp"]
  ```

### 🔍 Missing Configurations
**Status:** WARNUNG
**Observation:** `src/connectors/telegram_export.py` likely requires external libs (`telethon`?) not listed.
**Recommendation:** Audit imports in `src/connectors/` and add to `pyproject.toml`.

## 3. Architecture & Agents

### 👻 Undocumented Modules
**Status:** WARNUNG
**Observation:**
- `src/agents/` exists but is not described in `AGENTS.md`.
- `src/connectors/` exists but is not described in `AGENTS.md`.
- `src/memory/` exists but is not described in `AGENTS.md`.
**Impact:** Architecture drift. New developers relies on `AGENTS.md` which is out of sync.
**Recommendation:** Update `AGENTS.md` to include these new architectural components.

### 🔌 MCP Server Readiness
**Status:** WARNUNG
**Observation:** `src/mcp_server.py` exists but its Docker integration (`Dockerfile.mcp`, `docker-compose.mcp.yml`) needs verification against the `mcp` dependency version.
**Recommendation:** Ensure `mcp` package version in `pyproject.toml` matches the server implementation.

## 4. Summary of Actions

| Priority | Component | Issue | Fix |
|----------|-----------|-------|-----|
| 🔴 High | Dependencies | Split requirements | Consolidate into `pyproject.toml` |
| 🔴 High | Dependencies | Missing `mcp` package | Add `mcp` to `pyproject.toml` |
| 🟡 Medium | Docs | Root clutter | Move files to `docs/` |
| 🟡 Medium | Docs | Outdated `AGENTS.md` | Update with `src/agents`, `connectors` |
| 🟢 Low | Cleanup | Legacy folders | Delete `VO3LK3R_EVALPACK_*` |
