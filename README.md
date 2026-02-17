# vo3lkr-setup-check

**Multi-phase automation orchestrator** with compliance tracking, evaluation framework, and CI quality gates.

## 🌐 Metrics Dashboard
- Public URL: https://vo3lker.github.io/vo3lker-admin-pages/metrics-dashboard/
- Source: Built from this private repo and deployed to a separate public Pages repo.

## 🚀 Quick Start

### Installation (pip)
```powershell
# Install from wheel (recommended)
pip install https://github.com/Vo3lk3r/vo3lker-admin/releases/download/v0.5.0/vo3lkr-0.5.0-py3-none-any.whl

# Or install from source (development)
git clone https://github.com/Vo3lk3r/vo3lker-admin.git
cd vo3lker-admin/vo3lkr-setup-check
pip install -e .
```

### Usage (CLI)
```powershell
vo3lkr --help         # Show all commands
vo3lkr verify         # Run 9-step quality gate
vo3lkr eval           # Run evaluation framework
vo3lkr audit          # Check SSOT compliance
vo3lkr doctor         # Run diagnostics
```

📦 **For detailed packaging workflow**: See [PACKAGING.md](PACKAGING.md)

## 📚 Documentation

### Phases 6D-8: Performance Governance Framework

Complete structured documentation for the performance metrics implementation (Phase 6D), pipeline integration (Phase 7), and upcoming evaluation improvements (Phase 8):

**👉 START HERE**: [Documentation Index](docs/phase7_8/DOCUMENTATION_INDEX.md)

- **For Executives**: [FINAL_MERGE_ASSESSMENT.md](docs/phase7_8/FINAL_MERGE_ASSESSMENT.md) (15 min)
- **For Developers**: [QUICK_REFERENCE_Phase7_Phase8.md](docs/phase7_8/QUICK_REFERENCE_Phase7_Phase8.md) (30 min)
- **For Architects**: [PERFORMANCE_GOVERNANCE.md](docs/PERFORMANCE_GOVERNANCE.md) (1 hour)
- **Detailed Comparison**: [IST_ZUSTAND_vs_ROADMAP_MATRIX.md](docs/phase7_8/IST_ZUSTAND_vs_ROADMAP_MATRIX.md)

### Prerequisites (Development Setup)
- Python 3.12+
- PowerShell 7+ (for orchestrator commands)
- Git (for repo operations)

### Live-Run Safe Work (No Interference)
- `docs/ops/LIVE_RUN_NON_INTRUSIVE_TASKS.md` - tasks you can execute while autopilot runs
- `docs/youtube_factory/QUARANTINE_PRIORITY_PLAN.md` - prioritized fixes from quarantine history
- `docs/DOCKER_AUTOPILOT_RUNBOOK.md` - Docker Desktop + scheduler hardening runbook
- `docs/ops/BACKUP_RESTORE_ONEPAGER.md` - backup/restore drill one-pager
- `docs/phase7_8/REFACTOR_BRANCH_PREP_PLAN.md` - next refactor branch prep plan

### Setup (Development)
```powershell
# Clone repository
git clone https://github.com/Vo3lk3r/vo3lker-admin.git
cd vo3lker-admin/vo3lkr-setup-check

# Create virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install with development extras
pip install -e .[dev,eval]

# Run smoke tests
pytest -q

# Expected: 115 tests passing
```

---

## 📋 Commands

### Verify Workflow (9-Step Quality Gate)
```powershell
pwsh ./vo3lkr.ps1 verify
```

**Steps**:
1. Setup check (venv, dependencies)
2. Compilation check
3. Pip dependency check
4. Import tests
5. Pytest suite (115 tests)
6. Quality gate validation
7. Audit (SSOT registers + schemas)
8. Statepack generation
9. **Evaluation** (4 evaluators, 50 test scenarios)

**Output**: `output/VERIFY_SUMMARY.json`

### Autopilot (Full Pipeline)
```powershell
pwsh ./vo3lkr.ps1 autopilot -Verify -Statepack
```

Orchestrates: verify → ingest → content_build → case_pack → compliance_snapshot → statepack

**Output**: `output/AUTOPILOT_SUMMARY.json`, `output/AUTOPILOT_SUMMARY.md`

### Other Commands
```powershell
pwsh ./vo3lkr.ps1 bootstrap -Overwrite  # Initialize 01_SYSTEM baseline
pwsh ./vo3lkr.ps1 audit                 # Validate SSOT registers
pwsh ./vo3lkr.ps1 doctor                # Diagnostics + health check
pwsh ./vo3lkr.ps1 config:dump           # Redacted config snapshot
pwsh ./vo3lkr.ps1 cleanup               # Archive artifacts
```

---

## 🧪 Evaluation Framework

### Core Evaluators
1. **Data Integrity** - JSON/CSV validation, manifest checks
2. **Completion Rate** - Pipeline coverage (70% threshold)
3. **Step Accuracy** - Exit code + status validation
4. **Semantic Quality** - AI-powered clarity scoring (Claude Sonnet 4)

### CLI Usage
```powershell
# Run core evaluators (Data Integrity + Completion Rate)
python -m eval.run_evaluators --query verify_001 --output output/

# Run all evaluators (includes Step Accuracy + Semantic Quality)
python -m eval.run_evaluators --query verify_001 --output output/ --full
```

**Exit Codes**: 0=pass, 10=fail, 2=runtime error

**Documentation**: [docs/EVALUATORS.md](docs/EVALUATORS.md)

---

## 🏗️ Architecture

### Project Structure
```
vo3lkr-setup-check/
├── src/                      # Core automation modules
│   ├── automation.py         # Input processing + report generation
│   ├── case_pack.py          # Legal case bundle creation
│   ├── compliance_snapshot.py # Compliance audit exports
│   ├── hash_cache.py         # SHA256 caching (50-90% speedup)
│   └── deterministic_parallel.py # Order-preserving parallelization
├── eval/                     # Evaluation framework
│   ├── run_evaluators.py     # CLI orchestrator
│   └── evaluators/           # 4 evaluators (see above)
├── tests/                    # 115 tests (pytest)
│   ├── test_determinism.py   # Reproducibility regression tests
│   └── test_evaluator_runner.py # Evaluator CLI tests
├── 01_SYSTEM/                # SSOT (Single Source of Truth)
│   ├── registers/            # CSV data (legal_cases, deadlines, tasks)
│   └── schemas/              # JSON schemas for validation
└── .github/workflows/        # CI/CD pipelines
    ├── ci-smoke.yml          # Fast smoke tests (Phase 1)
    └── ci-quality.yml        # Full quality gate (Phase 2)
```

### Agent Architecture
See [AGENTS.md](AGENTS.md) for multi-agent orchestration details.

---

## 🔒 CI/CD Quality Gates

### CI Smoke Workflow (Phase 1)
**Triggers**: Push to `main` or `feat/**`, PRs to `main`

**Checks**:
- Python compilation
- Dependency conflicts
- Import smoke tests
- Core pytest suite

**Duration**: ~3-5 minutes

### CI Quality Workflow (Phase 2)
**Triggers**: Push to `main` or `feat/**`, PRs to `main`

**Checks**:
- Full pytest suite + coverage
- **Security scans**: `pip-audit` + `bandit` (baseline)
- **Type checking**: `mypy --strict` on core modules (baseline)
- Coverage artifact upload

**Duration**: ~5-8 minutes

**Non-blocking gates** (warn but don't fail):
- Security vulnerabilities found
- Type check issues
- Coverage below threshold

---

## 📊 Performance Optimizations

### Phase 1 Quick Wins (Merged)
- ✅ **Hash Caching** (50-90% speedup on repeated runs)
- ✅ **Deterministic Parallelization** (2-4x speedup on multi-file operations)
- ✅ **CI Smoke Workflow** (fast feedback loop)

### Benchmarks
- Verify workflow: ~8-10s (was 15-20s)
- Hash computation: ~100ms cached vs ~1s uncached
- Parallel file processing: 2-4x faster (4+ files)

---

## 🧬 Reproducibility

All workflows produce **deterministic outputs** (except timestamps).

**Validation**:
```powershell
pytest tests/test_determinism.py -v
```

**Coverage**:
- Automation reports (character counts stable)
- Hash computation (same file → same SHA256)
- Evaluators (same inputs → same results)
- Manifests (same artifacts → same structure)

---

## 📚 Documentation

- [AGENTS.md](AGENTS.md) - Multi-agent architecture
- [EVALUATORS.md](docs/EVALUATORS.md) - Evaluator framework contracts
- [ERROR_HANDLING.md](docs/ERROR_HANDLING.md) - Exit codes + error categories
- [TRACING.md](docs/TRACING.md) - OpenTelemetry observability
- [PHASE_4_5_IMPLEMENTATION.md](docs/archive/PHASE_4_5_IMPLEMENTATION.md) - Semantic evaluator details
- [docs/ssot/enterprise_operating_model_2026.yml](docs/ssot/enterprise_operating_model_2026.yml) - 12-domain operating baseline (SLO, DR, FinOps, Access, etc.)
- [docs/ssot/integration_tasks_2026.yml](docs/ssot/integration_tasks_2026.yml) - execution tracker with 10 completed tasks per domain
- [docs/policies/data_governance_request_flow.md](docs/policies/data_governance_request_flow.md) - request workflow for deletion/correction/legal-hold
- [docs/policies/secrets_rotation_playbook.md](docs/policies/secrets_rotation_playbook.md) - rotation and emergency secret handling baseline
- [docs/policies/dependency_governance_policy.md](docs/policies/dependency_governance_policy.md) - dependency review, CVE SLA, and license policy
- [docs/policies/supply_chain_security_policy.md](docs/policies/supply_chain_security_policy.md) - signing, provenance, and verification baseline
- [docs/policies/performance_review_playbook.md](docs/policies/performance_review_playbook.md) - monthly performance review and regression handling baseline
- [docs/policies/disaster_recovery_playbook.md](docs/policies/disaster_recovery_playbook.md) - recovery sequence, targets, and evidence baseline
- [docs/policies/incident_response_playbook.md](docs/policies/incident_response_playbook.md) - incident command and containment baseline
- [docs/policies/change_management_policy.md](docs/policies/change_management_policy.md) - risk scoring, rollback, approvals, and release guards baseline
- [docs/policies/api_contract_governance_policy.md](docs/policies/api_contract_governance_policy.md) - API schema, contract test, and deprecation baseline
- [docs/policies/access_governance_policy.md](docs/policies/access_governance_policy.md) - RBAC, MFA, recertification, and break-glass baseline
- [docs/policies/finops_policy.md](docs/policies/finops_policy.md) - budget control, anomaly review, and optimization baseline

---

## 🧑‍💻 Development

### Dependency Injection Wiring
The DI container wiring is intentionally scoped to avoid importing the entire `src` package during test startup.
- Only modules that use `Provide`/`@inject` should be wired.
- Avoid `container.wire(packages=["src"])` because it can import heavy modules (e.g. `src.mcp_server`).
- If you add new `Provide`/`@inject` usage, update `initialize_vo3lkr()` in `src/container.py`.

### Running Tests
```powershell
# All tests
pytest -q

# Smoke tests (fast, with timeout)
pwsh ./scripts/run_smoke.ps1

# Specific test file
pytest tests/test_determinism.py -v

# Parallel tests (requires pytest-xdist)
pytest -n auto -q

# With coverage
pytest --cov=src --cov=eval --cov-report=term-missing
```

### Quality Tooling (Free)
```powershell
# Install dev tooling
pip install -r requirements-dev.txt

# List nox sessions
nox --list

# Run quality sessions
nox -s lint
nox -s deptry
nox -s semgrep
nox -s schemathesis
nox -s tests

# Changed-lines coverage gate
diff-cover coverage.xml --compare-branch origin/main --fail-under=70
```

### Adding New Evaluators
See [docs/EVALUATORS.md](docs/EVALUATORS.md#adding-new-evaluators)

### Branch Strategy
- `main` - Production-ready code
- `feat/*` - Feature branches
- `fix/*` - Bugfix branches

**PR Requirements**:
- All tests passing (115/115)
- CI quality gates green
- Evaluators passing (if applicable)

---

## 🔧 Configuration

### Environment Variables
```bash
# Azure OpenAI (optional, for Semantic Quality Evaluator)
export AZURE_OPENAI_ENDPOINT="https://your-endpoint.openai.azure.com/"
export AZURE_OPENAI_API_KEY="your-api-key"
export AZURE_OPENAI_DEPLOYMENT="claude-sonnet-4"

# Tracing (optional)
export OTLP_ENDPOINT="http://localhost:4318"

# Debug paths (optional)
export VO3LK3R_DEBUG_PATHS=1

# Test/diagnostics
export VO3LK3R_SECRET_BACKEND="vault"   # or "env" / "stub"
export VO3LK3R_SMOKE_TEST="1"
export VO3LK3R_CONTROL_API_HEALTH_URL="http://127.0.0.1:8000/health"
export VO3LK3R_MCP_PING_CHECK="1"
export VO3LK3R_ALLOW_EXTERNAL="1"
```

### SSOT Configuration
See [01_SYSTEM/](01_SYSTEM/) for registers and schemas.

**Validation**: `pwsh ./vo3lkr.ps1 audit`

---

---

## 🏃 Running CI Locally

### Test Suite + Coverage

```bash
# Full test suite with coverage report
pytest -q --cov=src --cov-report=term-missing --cov-report=xml --basetemp .pytest_tmp

# Expected: 132/132 tests passing, 47.89% coverage (Phase 3 baseline)
```

### Pre-commit Hooks

```bash
# Run all local checks (mirrors GitHub Actions)
pre-commit run --all-files

# Expected: ruff, formatting, YAML/JSON validation, merge-conflict checks, gitleaks
```

### Control API (Health Checks)
```powershell
# Start control API
uvicorn src.ui.api:app --reload --port 8000

# Health endpoints
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/ready
```

### Security Audit

```bash
# Dependency vulnerability scan
pip-audit

# Static code analysis
bandit -r src -q

# Expected: urllib3 CVE (LOW), 9 LOW-severity bandit warnings (acceptable)
```

### Baseline Evaluation

```bash
# Run core evaluators (Data Integrity + Completion Rate)
python eval/runner.py --batch --output eval_out

# Run full evaluators (add Step Accuracy + Semantic Quality)
# Requires: AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY
python eval/runner.py --batch --output eval_out --full
```

### Full Verify Workflow

```powershell
# PowerShell: Run complete 9-step verification
pwsh ./vo3lkr.ps1 verify
```

---

## 📊 CI Artifacts & Baselines

### Coverage Baseline (Phase 3)
- **Current**: 47.89% (`src/` coverage)
- **Target Phase 4**: 65%
- **Target Phase 6**: 75%+
- **Enforcement**: Phase 4 (`--fail-under=50`), Phase 5+ graduated thresholds

See [COVERAGE_THRESHOLDS.md](docs/COVERAGE_THRESHOLDS.md) for details.

### Security Baseline
- **CVE Scan**: 1 finding (urllib3 2.6.2 → upgrade to 2.6.3)
- **Static Analysis**: 9 LOW-severity warnings (acceptable for DevOps tooling)

See [SECURITY_BASELINE.md](docs/SECURITY_BASELINE.md) for remediation roadmap.

### Performance Baseline
- **Test Suite**: ~15s (132 tests)
- **Pre-commit**: ~3-5s (all hooks)
- **Evaluation Core**: ~2.5s (50 scenarios)
- **Evaluation Full**: ~10-25s (50 scenarios + Azure OpenAI)

See [PERFORMANCE_BASELINE.md](docs/PERFORMANCE_BASELINE.md) for monitoring.

---

## 📝 Release Notes

### Phase 2 (January 2026)
- ✅ Evaluator framework (4 evaluators)
- ✅ Evaluator Runner CLI
- ✅ CI Quality Workflow (pytest + coverage + security + type checking)
- ✅ Determinism regression tests (4 tests)
- ✅ Documentation (EVALUATORS.md)

### Phase 1 (December 2025)
- ✅ Hash caching (50-90% speedup)
- ✅ Deterministic parallelization (2-4x speedup)
- ✅ CI Smoke Workflow
- ✅ ErrorContext API fixes

---

## 🆘 Support

**Issues**: [GitHub Issues](https://github.com/Vo3lk3r/vo3lker-admin/issues)

**Repository**: [Vo3lk3r/vo3lker-admin](https://github.com/Vo3lk3r/vo3lker-admin)

---

**Version**: 2.0.0 (Phase 2 Complete)
**License**: MIT
**Maintainer**: Vo3lk3r Team
