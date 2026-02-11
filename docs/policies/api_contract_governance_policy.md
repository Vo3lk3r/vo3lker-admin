# API Contract Governance Policy

## Objectives
- Keep API contracts stable and explicit.
- Detect breaking changes before release.
- Ensure consumers have predictable deprecation windows.

## Rules
1. OpenAPI spec is the source of truth for public interfaces.
2. Schema validation runs in CI for all API changes.
3. Contract tests are required for critical endpoints.
4. Breaking changes require explicit approval.
5. Deprecations must respect minimum timeline policy.

## Evidence
- API schema validation report
- Contract test results
- Version/deprecation decision log
