# Baseline Summary

- git_sha: `522a5fa`
- seed: `1337`
- threshold: `0.70`
- total: `80`
- passed: `40`
- pass_rate: `0.500`

## Top failure reasons

- `NON_ZERO_EXIT`: 25
- `LOW_COMPLETENESS`: 25
- `LOW_CLARITY`: 25
- `BELOW_QUALITY_THRESHOLD`: 25
- `EMPTY_PROMPT`: 15

## Error categories

- `VALIDATION`: 25
- `CONFIG`: 15

## Remediation hints

- Command failed (exit != 0). Check command syntax and dependencies.
- Output incomplete (< 50%). Check for partial failures or missing steps.
- Output unclear/garbled (< 50%). Check encoding and format.
- Overall quality < 50%. Review completeness and clarity metrics.
- Scenario missing prompt/command. Check input format in scenarios.jsonl.
