I will perform a comprehensive repository analysis focusing on the current codebase state.

### 1. Repository Forensics & Structure

* **Agent**: `repository-forensics`

* **Goal**: Analyze project structure, identify entry points, map dependencies, and detect dead code or orphaned resources.

* **Output**: Structural overview and identifying "hotspots".

### 2. Code Quality & Metrics

* **Tools**: `ruff` (Linting), `mypy` (Type Checking), `pytest --cov` (Coverage).

* **Actions**:

  * Run full linting scan to identify style/error patterns.

  * Run type checking to assess type safety coverage.

  * Run test suite with coverage to generate metrics.

  * (Optional) Cyclomatic complexity assessment via `ruff` or `radon` (if available).

### 3. Security & Secrets Audit

* **Agent**: `secrets-auditor`

* **Actions**:

  * Scan codebase for hardcoded credentials, tokens, and insecure patterns.

  * Review `.env.example` and config files for sensitive data exposure.

### 4. Dependency Review

* **Tools**: `pip`, manual review.

* **Actions**:

  * Analyze `requirements.txt` and `pyproject.toml` for outdated dependencies.

  * Check for known vulnerabilities in core dependencies (using available tools or version checks).

### 5. Performance Evaluation

* **Tools**: Internal performance scripts (`tools/track_performance_history.py`, `PERFORMANCE_SUMMARY.json`).

* **Actions**:

  * Review existing performance metrics and history.

  * Assess build/test execution times from recent runs.

### 6. Reporting

* **Deliverable**: `COMPREHENSIVE_ANALYSIS_REPORT.md`

* **Content**: Summary of findings, detailed metrics, identified technical debt, and prioritized recommendations for improvement.
