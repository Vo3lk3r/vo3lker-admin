# Observability Runbook: Service Degradation

## Trigger
- Alert from SLO burn-rate or synthetic probe failures.

## Immediate Actions (0-15 min)
1. Confirm degradation in dashboard and recent deploy history.
2. Identify impacted service and error type.
3. Open incident channel and assign incident commander.
4. Apply safe mitigations (rollback, scale, feature-flag disable).

## Diagnostics
1. Check p95 latency, error-rate, and queue-depth trends.
2. Correlate with dependency failures (DB, external APIs, connectors).
3. Verify resource pressure (CPU, memory, file descriptors).
4. Review recent code/config changes.

## Recovery
1. Stabilize user impact first.
2. Restore SLO within target window.
3. Continue monitoring for 30 minutes post-recovery.

## Exit Criteria
- Error budget burn returns below ticket threshold.
- Synthetic checks all green.
- Stakeholders notified.
