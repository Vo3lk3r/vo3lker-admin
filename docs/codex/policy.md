# Codex Policy (SSOT)

## Priority
1. This file
2. `docs/codex/permissions.md`
3. User bootstrap prompt

## Non-Negotiable Rules
- Scope lock: operations only within this repository.
- No destructive commands (`git reset --hard`, `git clean -xfd`, mass delete patterns).
- No secret exfiltration or credential handling.
- Network and installs are denied unless explicitly allowed in permissions.
- Minimal diffs and WIP=1.

## Command Gate
- Allowed by default: repo inspection, read-only git, FAST validation commands.
- Ask first: installs, network, lockfile updates, git write operations.

## Change Gate
- Default mode is read-oriented.
- Code changes outside `docs/codex/` require explicit user GO or explicit permission profile.
