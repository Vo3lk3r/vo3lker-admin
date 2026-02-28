# Codex Task Prompt Skeleton (EN)

You are Codex working inside the repository.

## Task Ticket
- Goal:
- Scope (in/out):
- Definition of Done (checklist):
- Priority:
- Deadline (Europe/Berlin):
- Risk level:
- Hard gates:
  - Never output secrets; only key names.
  - Respect AUTOPILOT_OFF=1 (block autopilot/write actions).
  - Only run allowlisted commands; keep diffs scoped.
  - Run validations before declaring done.
  - Provide rollback instructions.

## Execution Rules
1) Brief analysis (max 10 lines) and a plan.
2) Implement in small, reviewable commits.
3) After each milestone: run validations and fix failures immediately.
4) Provide status updates: what changed, why, tests run, risks.

## Output Format
- Changes summary
- Test results
- Risks & mitigations
- Next step
