# Supply Chain Security Policy

## Objectives
- Ensure trusted, verifiable release artifacts.
- Reduce risk from dependency and build pipeline compromise.

## Controls
1. Signed artifacts are required for release.
2. Build provenance attestation is required.
3. Unverified artifacts are blocked from deployment.
4. SBOM must be generated for each release candidate.
5. Trusted publisher policy applies to release workflows and actions.

## Evidence
- Release attestation bundle
- SBOM artifact
- Verification log
