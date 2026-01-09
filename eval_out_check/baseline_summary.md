# Baseline Summary

- git_sha: `11d2fe9`
- seed: `1337`
- threshold: `0.70`
- total: `106`
- passed: `78`
- pass_rate: `0.736`

## Top failure reasons

- `LOW_COMPLETENESS`: 28
- `LOW_CLARITY`: 28
- `BELOW_QUALITY_THRESHOLD`: 28
- `NON_ZERO_EXIT`: 28
- `EXPECTED_FAIL_MATCH`: 0

## Error categories

- `VALIDATION`: 28

## Remediation hints

- Command failed (exit != 0). Check command syntax and dependencies.
- Output incomplete (< 50%). Check for partial failures or missing steps.
- Output unclear/garbled (< 50%). Check encoding and format.
- Overall quality < 50%. Review completeness and clarity metrics.
