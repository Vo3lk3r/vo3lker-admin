# 🚀 Performance Governance Guide

This guide explains how vo3lkr monitors and maintains system performance using the automated governance framework.

## 📊 Performance Dashboards

We maintain two primary dashboards to track system health:

1.  **Performance & Governance Dashboard** (`output/performance_dashboard.html`)
    *   **Focus**: Long-term trends (30 days), verification timings, and governance violations.
    *   **Key Charts**:
        *   Verify Duration (Avg vs P95)
        *   Hashing Ratio (Warning if > 5%)
        *   Cache Hit Rate (Target > 80%)
        *   Evaluator Durations (Which evaluator is slow?)

2.  **Evaluation Summary Dashboard** (`eval/dashboard.html`)
    *   **Focus**: Results of the latest evaluation run.
    *   **Key Metrics**:
        *   Pass/Fail rates per evaluator.
        *   Token usage breakdown (Cost Governance).
        *   Detailed scenario logs.

## ⚠️ Governance Triggers

The system automatically detects regressions and inefficiencies:

| Trigger | Threshold | Severity | Action |
| :--- | :--- | :--- | :--- |
| **P95 Regression** | > 1.5x Baseline | High | Investigate bottleneck in recent commits. |
| **Hashing Ratio** | > 5.0% | Medium | Check file I/O or hashing algorithm efficiency. |
| **Cache Hit Rate** | < 80.0% | Medium | Verify shared state persistence and key stability. |
| **Token Usage** | > 3k (In) / 1k (Out) | Low | Review agent prompts for verbosity. |

## 🔔 Alerts

When a Nightly Evaluation run detects governance violations:
1.  An alert is sent to the **#performance-alerts** Slack channel.
2.  The violation is logged in `output/performance_history.json`.
3.  The `performance_dashboard.html` highlights the issue in red.

## 🛠️ How to Investigate a Regression

1.  **Check the Dashboard**: Identify if the regression is general (Verify Time) or specific to an evaluator (Evaluator Duration).
2.  **Compare History**: Look at the "Performance History" section to see when the regression started.
3.  **Local Profiling**: Run the evaluation locally with `--verbose` to see detailed timings.
4.  **Optimization**:
    *   **Hashing slow?** Reduce the number of files being tracked or optimize `SharedStateManager`.
    *   **Cache rate low?** Check if agent inputs are changing unnecessarily between runs.

---
*Status: Phase 9 Automated Monitoring Active ✅*
