# Security Scanning Checklist

## 1. Pre-Commit / Local Checks
- [ ] **Secrets Scan**: Run `git secrets --scan` or `trufflehog filesystem .` to check for hardcoded credentials before pushing.
- [ ] **Linting**: Run `flake8` or `pylint` to catch potential security issues in code logic.
- [ ] **Dependency Check**: Verify `requirements.txt` doesn't contain packages with known high-severity vulnerabilities (use `safety check` or `pip-audit`).
- [ ] **Configuration Audit**: Ensure local `.env` contains no secrets committed to git (check `.gitignore`).

## 2. Repository Audit (Periodic)
- [ ] **History Scan**: Scan full git history for past leaks using `gitleaks detect -v` or `BFG Repo-Cleaner`.
- [ ] **Access Control**: Review GitHub repository collaborators and team permissions (least privilege).
- [ ] **Branch Protection**: Ensure `main` branch requires PR reviews and status checks.

## 3. CI/CD Pipeline Checks
- [ ] **Secret Injection**: Verify secrets are injected via `${{ secrets.VAR_NAME }}` and never hardcoded in `.yml` files.
- [ ] **Log Scrubbing**: Ensure workflow logs don't output raw secret values (use `::add-mask::`).
- [ ] **Artifact Inspection**: Check build artifacts (zip files, docker images) to ensure no secrets are bundled.

## 4. Configuration Validation
- [ ] **.env.example**: Ensure it exists and covers all required environment variables without real values.
- [ ] **Default Values**: Check code for insecure default values (e.g., default passwords, `DEBUG=True` in prod).
- [ ] **Permissions**: Verify file permissions on config files (should be restrictive).

## 5. Dependency Management
- [ ] **Lock Files**: Ensure dependencies are pinned to specific versions.
- [ ] **Automated Updates**: Enable Dependabot or Renovate for security updates.
- [ ] **Supply Chain**: Audit new dependencies for reputation and maintenance status before adding.
