# Observability Runbook: Latency Spike

## Trigger
- `p95_latency_ms` exceeds SLO target or burn-rate alert fires.

## Triage Steps
1. Confirm affected endpoints/workflows.
2. Compare p50/p95/p99 to detect tail-latency amplification.
3. Check downstream latency (database, queue, external APIs).
4. Inspect thread/worker saturation and queue backlog.

## Mitigations
1. Reduce load using rate limits or queue shaping.
2. Scale workers for bottleneck service.
3. Temporarily disable non-critical background jobs.
4. Roll back recent high-impact change if correlation is strong.

## Validation
1. Verify p95 returns under target for at least 3 intervals.
2. Confirm error-rate did not regress during mitigation.
