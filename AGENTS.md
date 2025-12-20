# Vo3lk3r — Agent Instructions (Coding Agent / Autopilot)

You are operating as an autonomous coding agent in this repository.

## 1) Default Workflow
1) Read relevant instructions in .github/ (these are mandatory).
2) Identify the smallest change set that solves the task.
3) Plan the changes (bullets) before editing.
4) Apply changes with minimal diffs.
5) Produce a validation plan with exact commands.
6) Stop. Do not continue with extra improvements unless explicitly requested.

## 2) Safety & Scope
- Do not introduce new infrastructure, frameworks, or major refactors unless asked.
- Avoid changing file/folder conventions (especially output/, out/).
- Never commit secrets or credentials.
- Avoid network calls and telemetry unless explicitly requested.

## 3) Output Requirements
After each change, produce:
- Summary of changes
- Files touched (paths)
- Validation commands
- Risks and rollback steps (if applicable)

## 4) When blocked
If requirements are ambiguous:
- Make the smallest safe assumption.
- Document the assumption clearly.
- Provide alternatives (Plan A / Plan B).
