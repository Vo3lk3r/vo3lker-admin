# Baseline Summary

- git_sha: `78c5d7d`
- seed: `1337`
- threshold: `0.70`
- total: `106`
- passed: `64`
- pass_rate: `0.604`

## Top failure reasons

- `NON_ZERO_EXIT`: 27
- `LOW_COMPLETENESS`: 27
- `LOW_CLARITY`: 27
- `BELOW_QUALITY_THRESHOLD`: 27
- `EMPTY_PROMPT`: 15

## Error categories

- `VALIDATION`: 27
- `CONFIG`: 15

## Remediation hints

- Command failed (exit != 0). Check command syntax and dependencies.
- Output incomplete (< 50%). Check for partial failures or missing steps.
- Output unclear/garbled (< 50%). Check encoding and format.
- Overall quality < 50%. Review completeness and clarity metrics.
- Scenario missing prompt/command. Check input format in scenarios.jsonl.
