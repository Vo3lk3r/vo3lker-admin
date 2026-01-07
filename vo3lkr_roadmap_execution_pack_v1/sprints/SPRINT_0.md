# Sprint 0 — Repo Hygiene (2–4h)

## Objectives
- Make changes safe: formatting + CI smoke tests
- Establish config entry point

## Checklist
- [ ] Add pre-commit (format + lint)
- [ ] Add CI workflow (lint + tests)
- [ ] Create src/config.py scaffold and adopt minimal usage

## Acceptance
- pre-commit run -a passes
- CI green on a dummy PR
- src/config.py is the only place that reads env vars
