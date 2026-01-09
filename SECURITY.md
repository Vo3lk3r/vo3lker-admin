Sicherheitslücken bitte vertraulich an: janv92@gmx.de (Bestätigung binnen 72h).

## CI Security Checks

- pip-audit (dependencies) and Bandit (static analysis) run on every PR and push.
- Baseline is warn-only; findings are published in the job summary and uploaded as artifacts.
- Mid-term plan: gate on HIGH/CRITICAL pip-audit findings and "new findings only" policy.
