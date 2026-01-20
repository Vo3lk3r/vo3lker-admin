## Data Privacy & PII

- No real PII, IBANs, addresses, or sensitive personal data may be committed to this repository.
- All test data must be clearly marked as dummy or example.
- All secrets, API keys, and credentials must be stored in .env files (never committed) or injected via CI/CD secrets.
- Artifact and result folders (eval/results/, reports/, _artifacts_*) are gitignored by default.
## PowerShell ExecutionPolicy

The main orchestrator script (`vo3lkr.ps1`) and related automation scripts use:

```
pwsh -NoProfile -ExecutionPolicy Bypass -File .\vo3lkr.ps1 ...
```

**Why Bypass?**
- Ensures scripts run in CI/CD and developer environments without being blocked by local policy restrictions.
- Required for automation on some systems (e.g., GitHub Actions, Windows default policies).

**Security Recommendations:**
- Only run scripts from trusted sources. Do not use `-ExecutionPolicy Bypass` for untrusted or downloaded scripts.
- Review scripts before execution, especially in environments with elevated privileges.
- For production, consider using `-ExecutionPolicy RemoteSigned` or stricter, and sign scripts if possible.
- Document and audit all uses of `-ExecutionPolicy Bypass` in your automation workflows.

**References:**
- [Microsoft Docs: about_Execution_Policies](https://learn.microsoft.com/powershell/module/microsoft.powershell.core/about/about_execution_policies)

Sicherheitslücken bitte vertraulich an: janv92@gmx.de (Bestätigung binnen 72h).

## CI Security Checks

- pip-audit (dependencies) and Bandit (static analysis) run on every PR and push.
- Baseline is warn-only; findings are published in the job summary and uploaded as artifacts.
- Mid-term plan: gate on HIGH/CRITICAL pip-audit findings and "new findings only" policy.
