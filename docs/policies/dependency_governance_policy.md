# Dependency Governance Policy

## Objectives
- Reproducible builds with lockfiles.
- Fast remediation for critical vulnerabilities.
- Controlled introduction of new dependencies.

## Rules
1. Lockfile updates require code review.
2. Major version upgrades require impact notes.
3. Critical CVEs must be remediated within defined SLA.
4. Restricted licenses require explicit approval.
5. Dependency drift must be tracked in review notes.

## Operational Controls
- CI runs `deptry` baseline.
- Release pipeline includes SBOM generation.
- Monthly dependency review produces audit evidence.
