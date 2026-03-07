# Safety Rules — Vo3lk3r Automation Orchestrator

**Version**: 1.0  
**Status**: Active  
**Last Updated**: 2026-03-07

This document defines the mandatory safety rules for operating the Vo3lk3r automation system. All agents, scripts, and operators must comply with these rules.

---

## 1. Input Path Safety (Denylist)

### 1.1 Blocked Paths

The following paths are **always denied** as automation inputs. Processing any file or directory under these paths will raise a `ComplianceError` and halt execution.

| Path / Pattern | Reason |
|----------------|--------|
| `output`, `out` | Generated artifacts — never re-process outputs |
| `backup` | Backup archives — read-only, must not be processed |
| `.venv`, `venv` | Virtual environment — not source data |
| `.git` | Version control internals — must never be touched |
| `__pycache__` | Python bytecode cache — not source data |
| `node_modules` | JavaScript dependencies — not source data |
| `dist`, `build` | Build artifacts — must not be re-processed |
| `.pytest_cache`, `.mypy_cache` | Tool caches — not source data |
| `reports` | Internal reports — must not be re-processed |
| `.DS_Store`, `Thumbs.db` | OS metadata files — exclude always |

**Implementation**: `src/config.py` → `Settings.denylist`

### 1.2 Blocked File Extensions

| Extension | Reason |
|-----------|--------|
| `.pyc` | Compiled Python bytecode — not source |

**Implementation**: `src/config.py` → `Settings.denylist_ext`

### 1.3 Enforcement

- Any input path containing a denylist component (in any path segment) is **rejected immediately** with exit code `10` (COMPLIANCE_ERROR).
- This check runs before any file content is read.
- Violations are logged with the full denylist context for audit.

---

## 2. Compliance Gate Rules (Meta-Governor)

### 2.1 Hard Gate Categories

The following task categories **always require human review** (gate = true):

| Category | Description |
|----------|-------------|
| `BEHOERDEN` | Government / authority interactions |
| `RECHT` | Legal matters and documents |

Additionally, if any of the following flags are set, the gate is always triggered:

| Flag | Trigger |
|------|---------|
| `deadline_present` | A legal or compliance deadline is involved |
| `legal_document` | A legal document is being processed |

### 2.2 Risk-Based Gate Thresholds

The Meta-Governor scores risk on a 0–10 scale across five dimensions. A gate is triggered when **any dimension reaches the threshold**:

| Dimension | Threshold | Description |
|-----------|-----------|-------------|
| `legal` | ≥ 7 | Legal exposure or liability |
| `financial` | ≥ 7 | Financial transactions or commitments |
| `public` | ≥ 7 | Public-facing or brand-sensitive output |
| `security` | ≥ 7 | IT security impact |
| `operational` | ≥ 7 | System stability or data integrity risk |

### 2.3 Conditional Gate Rules

| Condition | Gate |
|-----------|------|
| Category = `BEHOERDEN` AND `risk.legal` ≥ 5 | Always gate |
| Flag `publish = true` AND `risk.public` ≥ 6 | Always gate |
| Confidence < 0.70 | Always gate (insufficient certainty) |

**Implementation**: `meta_governor_config.yaml`, `src/meta_governor_runner.py`

---

## 3. Data Safety Rules

### 3.1 No Real PII

**NEVER** commit real personally identifiable information (PII) to this repository:
- Names, addresses, IBANs, tax IDs
- Government-issued identifiers (e.g., Jobcenter case numbers with real names)
- Any data that can identify a real person

All test and example data must be clearly marked as dummy data.

### 3.2 Secrets Management

- **NEVER** commit API keys, passwords, tokens, or credentials to version control.
- Store secrets in `.env` files (never committed) or CI/CD secrets.
- Use `UPPER_CASE_WITH_UNDERSCORES` naming: `AZURE_OPENAI_API_KEY`, `GITHUB_TOKEN`.
- **Emergency**: If a secret is accidentally committed, revoke it immediately and rewrite git history.

**Reference**: `SECRETS_POLICY.md`

### 3.3 Patch Size Guard

Patch files in `patches/` must not exceed **25 MB** (configurable via `VO3LK3R_PATCH_MAX_MB`). This prevents accidental inclusion of large binary files or data dumps in version control.

---

## 4. Operational Safety Rules

### 4.1 Autopilot Kill Switch

If the environment variable `AUTOPILOT_OFF=1` is set, **no automated actions** are performed. This is a hard stop for emergency situations.

### 4.2 Path Allowlist (AI Automations Manager)

The AI Automations Manager is only permitted to read/write paths that are explicitly listed in `allowlist_bases`. Any path outside the allowlist triggers an immediate stop with audit logging.

### 4.3 Shell Command Restrictions

- Shell commands (`shell_command`) are **blocked by default**.
- Shell execution requires **both** `allow_shell: true` in configuration **AND** a global safety flag.
- Prefer `plugin_call` over direct shell commands wherever possible.

### 4.4 Task Failure Escalation

- If a task fails **3 times in a row**, it is **automatically paused**.
- Any "suspicious path" (outside the allowlist) triggers an **immediate STOP** with audit logging.
- All stops are logged with full context for post-incident review.

**Reference**: `tools/ai_automations_manager/runbooks/SAFETY_GATES_DE.md`

---

## 5. Publication Safety Rules

### 5.1 Default Deny Policy

Publication is **denied by default**. Only explicitly allowlisted paths may be published:

| Allowed for Publication | Reason |
|------------------------|--------|
| `exports/public/**` | Primary public export zone |
| `docs/public/**` | Public documentation |
| `README.md` | Project overview |
| `LICENSE` | License file |
| `docs/runbooks/**` | Runbooks (when explicitly selected) |

### 5.2 Always Denied for Publication

| Denied Pattern | Reason |
|----------------|--------|
| `**/.env*` | May contain secrets |
| `**/state/**` | Runtime state artifacts |
| `**/config/**` | Internal configuration |
| `**/reports/**` | Internal reports with sensitive context |
| `**/runtime/**` | Runtime artifacts |
| `**/imports/**` | Raw imported data |

**Exception**: `**/config.example*` files are safe to publish as templates.

**Implementation**: `policies/publish_policy.yml`, `tools/publish_guard.py`

---

## 6. Audit and Traceability

### 6.1 Append-Only Audit Log

All gate decisions and risk assessments are recorded in an **append-only** audit log (`audit.jsonl`). Entries are never modified or deleted.

### 6.2 Input Hashing

All processed inputs are SHA-256 hashed to provide proof of what was processed and to detect tampering.

### 6.3 Decision Ledger

Strategic and risk-relevant decisions are logged in `governance/decisions.jsonl`:
- Class C decisions: financial, legal, publication, data sharing, secrets, irreversible operations
- Strategic changes: policies, architecture, agent hierarchy, autopilot mode changes

**Reference**: `codex/META_CODEX_DECISION_LEDGER_PLUGIN_EN.md`

---

## 7. CI/CD Safety Rules

### 7.1 Secret Injection

- Secrets must be injected via `${{ secrets.VAR_NAME }}` in GitHub Actions workflows.
- **Never** hardcode secrets in workflow files.
- Use `::add-mask::` if a secret value must appear in script output.

### 7.2 Static Analysis

- `bandit` (SAST) and `pip-audit` (dependency vulnerabilities) run on every PR and push.
- HIGH/CRITICAL `pip-audit` findings block merges.
- Results are published as job summaries and artifacts.

### 7.3 Coverage Gate

- Test coverage must remain at or above **70%**.
- Maintain a buffer of ≥ 2pp above threshold to prevent flaky CI failures.

**Reference**: `CI_GUARDRAILS.md`, `SECURITY.md`

---

## 8. Enforcement Summary

| Rule | Enforcement Point | Exit Code |
|------|------------------|-----------|
| Input path in denylist | `src/automation.py:_is_denied()` | 10 (COMPLIANCE_ERROR) |
| Meta-governor gate triggered | `src/meta_governor_runner.py` | Gate flag = true |
| Patch file exceeds size limit | `vo3lkr.ps1` verify step | Non-zero |
| Publication of denied path | `tools/publish_guard.py` | 1 |
| Secret detected in commit | Pre-commit hook / CI scan | CI failure |

---

## References

- [`SECRETS_POLICY.md`](SECRETS_POLICY.md) — Full secrets management policy
- [`PRIVACY.md`](PRIVACY.md) — PII and data privacy rules
- [`SECURITY.md`](SECURITY.md) — Security baseline and CI checks
- [`CI_GUARDRAILS.md`](CI_GUARDRAILS.md) — CI/CD guardrails and coverage thresholds
- [`policies/publish_policy.yml`](policies/publish_policy.yml) — Publication policy
- [`meta_governor_config.yaml`](meta_governor_config.yaml) — Meta-Governor gate configuration
- [`tools/ai_automations_manager/runbooks/SAFETY_GATES_DE.md`](tools/ai_automations_manager/runbooks/SAFETY_GATES_DE.md) — AI automation safety gates (DE)
- [`SCANNING_CHECKLIST.md`](SCANNING_CHECKLIST.md) — Security scanning checklist
