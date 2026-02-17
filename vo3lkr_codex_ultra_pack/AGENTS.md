# AGENTS.md — VO3LK3R Repo Guidance (Root Scope)

## Mandatory Governance
- ALL agents MUST follow: ./GLOBAL_WORK_INSTRUCTION.md
- Start every task by filling: ./TASK_TEMPLATE.md

## Workflow (must)
- Work in small, verifiable steps.
- Prefer greppable names: use exact file paths, symbols, and commands.
- Provide pass/fail checks; run existing tests if present.

## Safety
- Never print or commit secrets.
- Never delete data without a backup plan + escalation.

## Reporting
- Every meaningful change must include:
  - Added / Changed / Fixed / Risks / Next
  - Files touched
  - How validated (tests/smoke) or why skipped
