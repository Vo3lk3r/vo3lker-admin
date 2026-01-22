# Secrets Management Policy

## 1. Overview
This policy defines the standards for managing secrets, credentials, and sensitive configuration within the Vo3lk3r ecosystem. It applies to all developers, automated agents, and CI/CD pipelines.

## 2. Classification
Secrets are defined as any data that, if exposed, could compromise the security of the system. This includes but is not limited to:
- API Keys (e.g., Azure OpenAI, GitHub Tokens)
- Database Credentials
- Private Keys (SSH, GPG)
- Session Tokens
- Internal Service Passwords

## 3. Storage Standards

### 3.1 Local Development
- **NEVER** commit secrets to version control (Git).
- Store secrets in a local `.env` file at the repository root.
- Ensure `.env` is listed in `.gitignore`.
- Use `.env.example` to document required variables without real values.

### 3.2 CI/CD Pipelines (GitHub Actions)
- Use [GitHub Secrets](https://docs.github.com/en/actions/security-guides/encrypted-secrets) for all credentials.
- Inject secrets as environment variables in workflow steps.
- **DO NOT** print secrets to build logs.
- Use `add-mask` command if a secret must be manipulated in scripts.

### 3.3 Production
- Use a dedicated secrets manager (e.g., Azure Key Vault, AWS Secrets Manager) where applicable.
- For containerized deployments, inject secrets via environment variables at runtime.

## 4. Naming Conventions
- Use `UPPER_CASE_WITH_UNDERSCORES`.
- Prefix with provider or service name.
- Examples:
  - `AZURE_OPENAI_API_KEY` (Correct)
  - `openaiKey` (Incorrect)
  - `DB_PASSWORD_PROD` (Correct)

## 5. Rotation Policy
- **Routine Rotation**: Rotate critical API keys (like OpenAI) every 90 days.
- **Emergency Rotation**: Rotate immediately if accidental exposure is suspected.
- **Procedure**:
  1. Generate new key.
  2. Update CI/CD secrets and local `.env`.
  3. Verify application connectivity.
  4. Revoke old key.

## 6. Incident Response
If a secret is committed to the repository:
1. **Revoke** the secret immediately at the provider level.
2. **Rotate** the credential.
3. **Rewrite** Git history to remove the commit (using `git filter-repo` or BFG), or squash the commit if not yet pushed.
4. **Audit** access logs for suspicious activity during the exposure window.

## 7. Automated Scanning
- Pre-commit hooks should check for high-entropy strings or known secret patterns.
- CI pipelines must run secret scanning tools (e.g., Gitleaks, TruffleHog).

## 8. Compliance
- **Audit**: Periodic reviews of `.env.example` and CI/CD configurations.
- **Minimization**: Only grant the permissions necessary for the specific task (Principle of Least Privilege).
