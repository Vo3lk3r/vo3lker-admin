# Performance Review Playbook

## Scope
- Workflow and API latency budgets
- Error-rate regression
- Resource saturation and queue growth

## Monthly Review Steps
1. Compare current p95/p99 latency against budget targets.
2. Analyze top regressions by workflow and endpoint.
3. Review load and soak test outcomes.
4. Identify root causes for budget misses.
5. Prioritize optimization actions by impact.

## Operational Rules
- Any budget breach requires owner-assigned remediation.
- Repeated regressions trigger architecture review.
- Performance evidence must be written to audit report.
