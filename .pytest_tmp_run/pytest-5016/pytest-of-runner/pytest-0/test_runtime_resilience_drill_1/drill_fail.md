# Phase6 Runtime Resilience Drill Report

- Generated: 2026-04-24T18:23:25.957384+00:00
- Status: `FAIL`
- Fail count: `2`

## Steps

| Step | Status | Reason |
|---|---|---|
| prepare_state | ok |  |
| inject_fault | ok |  |
| detect_fault | ok |  |
| recover_from_backup | fail | injected_failure |
| verify_recovered_state | fail | hash_mismatch |

