# Observability Runbook: Error-Rate Spike

## Trigger
- Error-rate exceeds SLO threshold or sev alert from burn-rate policy.

## Triage Steps
1. Identify dominant error classes (4xx/5xx/timeout).
2. Isolate affected component and deployment window.
3. Verify dependency health and credentials/secrets status.
4. Validate whether failure is partial or system-wide.

## Mitigations
1. Roll back suspected release if blast radius is broad.
2. Apply circuit breaker/fallback path where available.
3. Re-route traffic from unhealthy node/instance.
4. Increase retries only if downstream stability is confirmed.

## Validation
1. Error-rate below threshold for 3 consecutive intervals.
2. Synthetic probes pass for all critical paths.
3. Incident timeline updated with root-cause hypothesis.
