# PR Draft: Cleanup + Quality Gate Basis

## Title
`chore: cleanup baseline with quality-gate/governance foundation`

## Branch
`chore/cleanup-quality-gate-basis`

## Scope (non-mixed)
1. CI/Workflow baseline for quality gates and governance.
2. Runbooks, audit policy, ownership matrix, smoke report.
3. Tooling/scripts/test bundle for quality-gate and stability operations.

## Commits
- `91862bc6` feat(ci): add quality-gate and governance workflow baseline
- `ec22bdea` docs: add runbooks, audit policy, ownership matrix, and smoke report
- `b844ec4d` feat(tools): add automation, quality-gate, and stability tooling bundle

## Why
- Aktiviert strukturierte Gate-/Governance-Checks.
- Reduziert operativen Drift via klare Runbooks und lokale Cleanup-Automation.
- Bietet reproduzierbare Toolchain für Scorecards, Readiness und Policy-Audits.

## Validation
- Tools smoke check report: `docs/runbooks/TOOLS_SMOKE_CHECK_2026-03-01.md`
- Scheduled task registered: `TempArtifactCleanup` (daily 03:30)

## Rollback
1. Revert commit `b844ec4d`
2. Revert commit `ec22bdea`
3. Revert commit `91862bc6`

## Notes
- Push/PR war in dieser Session wegen fehlendem GitHub-Netzwerkzugriff nicht möglich.
