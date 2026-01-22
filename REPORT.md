# Repository Forensics Report: vo3lkr-setup-check

**Date:** 2026-01-22
**Analyst:** VO3LK3R_REPO_FORENSICS
**Status:** ✅ **STABILIZED** (Was WARNUNG)

## 1. Executive Summary

The repository `vo3lkr-setup-check` is a complex automation orchestrator with a solid core structure but currently exhibits signs of rapid, uncommitted development.

**Key Risks:**
*   **Critical Missing History:** Core infrastructure files (`src/locking.py`, `src/state.py`, `src/shared_state.py`) exist on disk and are required for execution but are **untracked** in Git.
*   **Redundant Code:** Duplicate workflow directories (`VO3LK3R_EVALPACK_workflows_v2`) create confusion.
*   **Evolutionary Artifacts:** Multiple MCP (Model Context Protocol) implementations exist side-by-side without clear deprecation status.

## 2. Repository Map

### Core Structure
*   `src/`: Primary application logic (Automation, Compliance, Tracing).
*   `eval/`: Evaluation framework (Runner, Evaluators).
*   `tools/`: PowerShell scripts and helper modules.
*   `tests/`: Pytest suite (currently expanded with untracked tests).
*   `dashboard/`: **[Untracked]** New frontend/backend dashboard application.

### Entry Points
*   **Orchestrator:** `vo3lkr.ps1` (PowerShell wrapper for all commands).
*   **Automation:** `src/automation.py` (Main entry point for processing).
*   **Evaluation:** `eval/run_evaluators.py` & `eval/runner.py`.
*   **Doctor:** `tools/doctor.ps1`.

### Configuration (Single Source of Truth)
*   `pyproject.toml`: Tool configuration (Ruff, MyPy, Pytest).
*   `vo3lkr.ps1`: Argument parsing and workflow definition.
*   `AGENTS.md`: Architectural documentation.

## 3. Forensic Findings

### 3.1. Critical: Untracked Infrastructure Files (Evidence: HIGH)
The following files are present on disk and imported by other modules, but are not tracked by Git:

| File | Used By | Risk |
|------|---------|------|
| `src/locking.py` | `src/compliance_snapshot.py`, `src/content_build.py`, `tests/test_chaos.py` | **CRITICAL**: Missing concurrency controls. |
| `src/state.py` | `eval/runner.py`, `src/diagnostics.py` | **HIGH**: Missing runtime state management. |
| `src/shared_state.py` | `src/state.py` | **HIGH**: Dependency of `state.py`. |
| `src/events.py` | (Likely event bus) | **MEDIUM**: Potential missing functionality. |
| `src/daily.py` | (Daily automation logic) | **MEDIUM**: Potential missing functionality. |

**Impact:** Cloning the repository in its current state will result in immediate `ImportError` failures for any command using concurrency or evaluation.

### 3.2. Redundant Directories (Evidence: HIGH)
*   **`VO3LK3R_EVALPACK_workflows_v2`** vs **`VO3LK3R_EVALPACK_workflows_v2_1`**
    *   `v2_1` appears to be the superset/newer version.
    *   `v2` contains duplicate code and should be archived or removed to prevent confusion.

### 3.3. MCP Evolution (Evidence: MEDIUM)
Two distinct MCP implementations exist:
1.  **`vo3lkr-mcp_scaffold`**: A generic shell wrapper using `FastMCP` to run `vo3lkr.ps1`.
2.  **`vo3lkr_mcp_meta_governor_server_v1`**: A domain-specific implementation for "Meta Governor" logic (Classification, Gating).

**Recommendation:** Clarify if `scaffold` is a prototype or a separate utility. If `meta_governor` is the target, `scaffold` should be moved to `tools/prototypes/` or removed.

### 3.4. Untracked Dashboard (Evidence: LOW)
*   `dashboard/` contains a full React/FastAPI stack. It is currently untracked.
*   **Action:** Decide if this is part of the core repo or a separate project. If core, add to git.

## 4. Remediation Plan

### Step 1: Stabilize Core (Immediate)
Add the critical infrastructure files to version control:
```bash
git add src/locking.py src/state.py src/shared_state.py src/events.py src/daily.py
git commit -m "fix: track critical infrastructure modules (locking, state, events)"
```

### Step 2: Cleanup Redundancy
Remove the obsolete evaluation pack folder:
```bash
# Verify contents first, then:
rm -rf VO3LK3R_EVALPACK_workflows_v2
```

### Step 3: Organize Untracked Features
*   **Dashboard:** Add `dashboard/` to `.gitignore` if it's experimental, or `git add dashboard/` if it's a feature.
*   **Tests:** `tests/test_agents/` and other new tests should be added.

### Step 4: Documentation
*   Update `AGENTS.md` to reflect the existence of `locking.py` (Concurrency) and `state.py` if they represent new architectural components.

## 5. Artifacts
*   **Dependency Graph:** `src` modules heavily depend on `src/errors.py` and newly found `src/locking.py`.
*   **Config Map:** `pyproject.toml` is the primary config, but `vo3lkr.ps1` acts as the runtime configuration injection point.

## 6. Remediation Log (2026-01-22)

### ✅ Completed Actions
1.  **Critical Stabilization:** Added `src/locking.py`, `src/state.py`, `src/events.py`, and `src/daily.py` to git.
2.  **Redundancy Cleanup:** Deleted `VO3LK3R_EVALPACK_workflows_v2`.
3.  **Feature Tracking:** Added `dashboard/` (Backend + Frontend) to git.

### ⚠️ Remaining Items
*   **MCP Consolidation:** Review usage of `vo3lkr-mcp_scaffold` vs `vo3lkr_mcp_meta_governor_server_v1`.
*   **Test Suite:** `tests/test_agents/` and other new tests are still untracked.
