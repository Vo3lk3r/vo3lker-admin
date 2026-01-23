# Phase 5 Execution Plan: Dashboard Integration & Human-in-the-Loop

**Status**: In Progress
**Start Date**: 2026-01-23
**Previous Phase**: Phase 4 (Evaluation & Governance) - Completed

---

## 1. Overview
Phase 5 focuses on making the backend capabilities (Agents, Tracing, Cost Control, Evaluation) visible and controllable through the **VO3LK3R Command Center Dashboard**. We will also introduce "Human-in-the-Loop" (HITL) checkpoints to allow operators to intervene in agent workflows.

## 2. Key Objectives

### 2.1 UI-01: Cost & Metrics Visualization
**Goal**: Surface the new Token Budgeting data in the dashboard.
*   [ ] **Backend**: Expose `TokenBudgetManager` status via API endpoint `/metrics/cost`.
*   [ ] **Frontend**: Create `CostWidget` component showing:
    *   Daily Usage vs. Budget (Progress Bar).
    *   Cost per Agent run.
    *   Alert state (if budget exceeded).

### 2.2 UI-02: Enhanced Agent Observability
**Goal**: Visualize the rich metadata from Phase 3 & 4.
*   [ ] **Backend**: Update `GET /agents/runs` to include `token_usage`, `eval_score`, and `retries_used`.
*   [ ] **Frontend**: Update `Agents.tsx` / `Traces.tsx` to display:
    *   Evaluation Scores (Green/Red indicators).
    *   Retry counts (yellow warning if > 0).
    *   Detailed "Thinking" logs (from SmartRetry analysis).

### 2.3 HITL-03: Human-in-the-Loop (HITL) Interventions
**Goal**: Allow operators to approve critical actions or help stuck agents.
*   [ ] **Orchestrator**: Implement `ApprovalNode` that pauses execution until API signal.
*   [ ] **Backend**: Add `POST /tasks/{id}/approve` and `POST /tasks/{id}/reject`.
*   [ ] **Frontend**: Add "Pending Approval" queue in the dashboard.

## 3. Execution Timeline

| Task ID | Description | Priority | Estimated Duration |
| :--- | :--- | :--- | :--- |
| **UI-01** | Cost & Metrics API + UI | High | 1 Day |
| **UI-02** | Agent Observability (Evals/Traces) | Medium | 1 Day |
| **HITL-03** | Approval Workflow (Backend + UI) | Medium | 2 Days |

## 4. Deliverables
1.  Updated Dashboard (Frontend & Backend).
2.  `ApprovalNode` class in Orchestrator.
3.  New API endpoints for Cost & Control.

## 5. Risk Management
*   **Risk**: Dashboard lag with high trace volume.
    *   *Mitigation*: Pagination for trace logs; summary metrics only for main view.
*   **Risk**: Orchestrator hangs on awaiting approval.
    *   *Mitigation*: Configurable timeouts for approvals (default: 24h).

---

**Authorized by**: VO3LK3R_ARCHITECT
