# SECURITY.md (Threat Model & Wording)

## 1. Threat Model
- **What we protect**: Shared state integrity, agent budget allocation, and operational secrets.
- **Against what**: Prompt injection, kognitiven drift, unauthorized budget consumption, and state corruption.
- **What not**: Local machine security (assumes a trusted host environment).

## 2. Key & Secret Handling
- **No Hardcoding**: Secrets are never stored in code.
- **Environment Variables**: Managed via `.env` (ignored by git) or CI/CD secrets.
- **Rotation**: Keys should be rotated every 90 days.

## 3. Cryptography & Resilience
- **Quantum-Resilient Sync (Simulation/Experiment)**:
  - **Status**: Verified Simulation (Phase 145).
  - **Evidence**: [EVID-004](evidence/manifest.json)
  - **Method**: AES-256-GCM for encryption, SHA3-512 for key derivation.
  - **Scope**: Cross-repo agent communication and Redis-based state.
  - **Note**: "Quantum-Resilience" is a simulated Lattice-inspired approach and should not be treated as a production-grade cryptographic guarantee.

## 4. Guardrails (Adversarial Guard)
- **Deep Scan**: LLM-based analysis of inputs/outputs for malicious patterns (Phase 122).
- **Omega Interlock**: Immediate shutdown on critical alignment drift (> 0.70).

## 5. CI Security
- **pip-audit**: Checks for vulnerable dependencies on every push.
- **Bandit**: Static analysis for common Python security issues.
- **ExecutionPolicy**: PowerShell scripts use `Bypass` in CI for automation; developers should use `RemoteSigned` locally.
