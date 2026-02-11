# Disaster Recovery Playbook

## Scope
- Shared state
- Audit and revenue logs
- Workflow artifacts

## Recovery Sequence
1. Declare DR event and assign commander.
2. Assess blast radius and select recovery tier.
3. Restore critical datasets from verified backup.
4. Validate integrity and service health.
5. Resume traffic in controlled stages.

## Targets
- RTO: as defined in SSOT
- RPO: as defined in SSOT

## Evidence
- Recovery timeline
- Restored asset list
- Validation results and residual risks
