# Data Governance Request Flow

## Scope
- Privacy delete requests
- Data correction requests
- Legal hold exceptions

## Intake
1. Open ticket with request type, requester, and affected dataset.
2. Classify data sensitivity (`internal`, `confidential`, `secret`).
3. Assign compliance owner and due date based on SLA.

## Validation
1. Verify requester authorization.
2. Identify impacted systems and artifacts.
3. Record legal/regulatory constraints.

## Execution
1. Apply deletion/correction in primary data store.
2. Propagate changes to derived artifacts and caches.
3. Record evidence (timestamps, operator, affected records).

## Closure
1. Confirm completion within policy SLA.
2. Attach evidence to audit record.
3. Mark ticket resolved and schedule review if recurring issue detected.
