# Branch Protection Hardened

## Ziel
Konsistente Merge-Sicherheit mit klaren Required Checks.

## Profil
Policy-Datei: `config/branch_protection_policy.json`  
Empfohlen für produktive Branches: `hardened`

## Required Checks (hardened)
- `Quality Gate Unified`
- `Decision Ledger Guard`
- `Docs Drift Check`
- `Gate Matrix Validate`
- `KPI Data Contract`
- `Security Smoke`
- `Test Impact`

## Review-Regeln
- Required approvals: `2`
- Require review from CODEOWNERS: `true`
- Dismiss stale approvals: `true`
- Require conversation resolution: `true`

## Merge-Regeln
- Require linear history: `true`
- Allow squash merge: `true`
- Allow merge commits: `false`
- Allow rebase merge: `true`

## Audit
Lokal:
```powershell
python tools/branch_protection_report.py --profile hardened
```

CI:
- Workflow: `Branch Protection Policy Audit`
