# legal_officer Playbook

## Objective
Operate responsibilities for role $r with policy-first execution.

## Workflow
1. Review incoming tickets and risk labels.
2. Validate required approvals and policy constraints.
3. Execute assigned workflow steps with audit logging.
4. Attach artifacts and update ticket status.
5. Escalate incidents per org escalation rules.

## Guardrails
- Respect sandbox root restrictions.
- Do not expose secret values.
- Destructive actions require APPROVE_DESTRUCTIVE_STEP.
- Keep network disabled by default.
