# AGENTS.md (snippet)

This repository uses an agent-first workflow.

## Non-negotiables
- Never reveal or log secrets; only key names.
- Keep diffs scoped to the task ticket.
- Run validations before marking a milestone complete.
- Prefer small commits with clear messages.
- If requirements are unclear or scope expands: stop and ask.

## Safety gates
- Respect AUTOPILOT_OFF=1.
- Do not run destructive commands.
- Only use allowlisted paths/actions.

## Reporting
After work: report what changed, why, tests run, and any remaining risk.
