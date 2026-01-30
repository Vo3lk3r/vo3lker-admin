# Performance Budgets

## Latency Budgets
| Component | Metric | Budget | Governance |
|-----------|--------|--------|------------|
| **Verify Workflow** | Total Duration | < 45s | Warn (P95) |
| **Semantic Eval** | Latency / Query | < 5s | Warn |
| **Core Eval** | Latency / Run | < 2s | Fail |

## Cost Budgets
| Component | Metric | Budget | Governance |
|-----------|--------|--------|------------|
| **AI Call** | Input Tokens | < 3000 | Warn |
| **Run Total** | Total Tokens | < 100k | Alert |

## Governance Implementation
- **PerformanceGovernanceEvaluator**: Checks latency regressions.
- **CostGovernanceEvaluator**: Checks token usage limits.
- **Policy**: Warn-only (does not break build), allows "Partial" success status.
