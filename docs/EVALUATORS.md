# Evaluator Framework Documentation

## Overview

The vo3lkr evaluation framework provides automated quality gates for automation outputs. Evaluators validate data integrity, pipeline completeness, step accuracy, and semantic quality.

**Location**: `eval/`

---

## Architecture

### Evaluator Base Contract

All evaluators implement the **callable protocol**:

```python
class Evaluator:
    def __call__(
        self,
        *,
        query_id: str,
        output_dir: str | Path,
        **kwargs
    ) -> dict:
        """
        Evaluate automation outputs.

        Args:
            query_id: Test query identifier (e.g., "verify_001")
            output_dir: Directory containing outputs to evaluate
            **kwargs: Additional evaluator-specific arguments

        Returns:
            {
                "query_id": str,
                "status": "pass" | "partial" | "fail",
                "reason": str,  # Human-readable explanation
                ...             # Evaluator-specific metrics
            }
        """
```

**Status Values**:
- `"pass"`: All checks passed
- `"partial"`: Some checks passed, non-critical failures
- `"fail"`: Critical checks failed

---

## Core Evaluators

### 1. Data Integrity Evaluator

**Module**: `eval/evaluators/data_integrity.py`

**Purpose**: Validates data format, schema compliance, and manifest integrity.

**Checks**:
- JSON/CSV format validity
- Manifest field presence (`sha256`, `bytes`, `path`)
- Cross-file consistency

**Output Schema**:
```json
{
    "query_id": "verify_001",
    "format_compliance": true,
    "manifest_integrity": true,
    "invalid_json": [],
    "missing_manifest_fields": {},
    "json_files_checked": 3,
    "manifest_files_checked": 2,
    "status": "pass",
    "reason": "JSON valid: true, Manifests valid: true"
}
```

**Example Usage**:
```python
from eval.evaluators import DataIntegrityEvaluator

evaluator = DataIntegrityEvaluator()
result = evaluator(query_id="test_001", output_dir="output/")

if result["status"] == "fail":
    print(f"Integrity check failed: {result['reason']}")
    print(f"Invalid files: {result['invalid_json']}")
```

---

### 2. Completion Rate Evaluator

**Module**: `eval/evaluators/completion_rate.py`

**Purpose**: Validates pipeline coverage and artifact presence.

**Checks**:
- Expected outputs present (auto-detected from query type)
- Coverage rate vs. threshold (default: 70%)
- Glob pattern support (e.g., `statepack*.zip`)

**Output Schema**:
```json
{
    "query_id": "verify_001",
    "completion_rate": 1.0,
    "missing_outputs": [],
    "present_outputs": ["VERIFY_SUMMARY.json", "quality_gate_result.json"],
    "status": "pass",
    "reason": "Completion rate: 100.0% (threshold: 70%)"
}
```

**Example Usage**:
```python
from eval.evaluators import CompletionRateEvaluator

evaluator = CompletionRateEvaluator()
result = evaluator(query_id="autopilot_002", output_dir="output/")

if result["completion_rate"] < 0.7:
    print(f"Missing outputs: {result['missing_outputs']}")
```

**Auto-Detection**:
- `verify_*` queries → expect `VERIFY_SUMMARY.json`, `quality_gate_result.json`, `audit_result.json`
- `autopilot_*` queries → expect `AUTOPILOT_SUMMARY.json`, `AUTOPILOT_SUMMARY.md`, `statepack*.zip`

---

### 3. Step Accuracy Evaluator

**Module**: `eval/evaluators/step_accuracy.py`

**Purpose**: Validates step execution correctness (exit codes, status transitions).

**Checks**:
- Exit code matches expected value
- Step names match expected sequence
- Status values valid (`ok`, `fail`, `skip`, `dryrun`)

**Output Schema**:
```json
{
    "query_id": "verify_001",
    "exit_code_match": true,
    "exit_code_accuracy": 1.0,
    "steps_match_rate": 0.9,
    "step_details": { ... },
    "overall_accuracy": 0.95,
    "status": "pass"
}
```

---

### 4. Semantic Quality Evaluator

**Module**: `eval/evaluators/semantic_quality.py`

**Purpose**: AI-powered evaluation of output completeness and clarity.

**Scoring**:
- **Completeness (60%)**: All expected outputs present, no critical errors
- **Clarity (40%)**: Clear status messages, actionable error messages

**AI Backend** (Optional, deprecated):
- Azure OpenAI was previously supported but is no longer required
- Fallback: Code-based heuristics (exit code + status checks) — always active

**Configuration** (optional, no longer required):
```bash
# Azure credentials are optional; semantic evaluator uses fallback heuristics if absent
export AZURE_OPENAI_ENDPOINT="https://your-endpoint.openai.azure.com/"
export AZURE_OPENAI_API_KEY="your-api-key"
export AZURE_OPENAI_DEPLOYMENT="claude-sonnet-4"
```

**Output Schema**:
```json
{
    "query_id": "verify_001",
    "score": 0.85,
    "completeness": 0.9,
    "clarity": 0.8,
    "status": "pass",
    "reason": "Strong completeness with clear messaging"
}
```

---

### 5. Performance Governance Evaluator

**Module**: `eval/evaluators/performance_governance.py`

**Purpose**: Ensures performance does not degrade over time (Phase 8).

**Key Metrics**:
- **P95 Latency Regression**: Trigger if current verify time > `p95_regression_multiplier * historical_avg`
- **Hashing Overhead**: Trigger if `hashing_seconds / verify_total_seconds > hashing_ratio_max`
- **Cache Hit Rate**: Trigger if `cache_hit_rate < cache_hit_rate_min`

**Configuration**:
- **Threshold Profiles**: `config/performance_governance_thresholds.json`
  - `default`: legacy-compatible thresholds
  - `phase4_strict`: tighter thresholds used by CI blocking gate
- **Mode**:
  - warn-only by default (`status="partial"` on violations)
  - blocking if `strict_mode=True` (`status="fail"` on violations)
- **History File**: `performance_history.json`

**Output Schema**:
```json
{
    "query_id": "verify_001",
    "status": "partial",
    "score": 0.5,
    "violations": ["P95_REGRESSION", "HASHING_RATIO_HIGH"],
    "recommendations": ["Optimize hashing logic", "Check network latency"],
    "severity": "warning"
}
```

---

## Evaluator Runner CLI

**Module**: `eval/run_evaluators.py`

Orchestrates all evaluators and aggregates results.

**Usage**:
```bash
# Core evaluators only (Data Integrity + Completion Rate)
python -m eval.run_evaluators --query verify_001 --output output/

# All evaluators (includes Step Accuracy + Semantic Quality)
python -m eval.run_evaluators --query verify_001 --output output/ --full

# Custom output directory
python -m eval.run_evaluators --query autopilot_002 --output output/ --out-dir eval_results/

# Verbose logging
python -m eval.run_evaluators --query verify_001 --output output/ -v

# Domain profile (resolved from eval/profiles/*.json)
python -m eval.run_evaluators --query verify_001 --output output/ --profile compliance_gate_v1

# Domain profile by direct path
python -m eval.run_evaluators --query verify_001 --output output/ --profile eval/profiles/release_readiness_v1.json
```

**Domain Profiles (Phase 5)**:
- `eval/profiles/compliance_gate_v1.json`
- `eval/profiles/release_readiness_v1.json`

Profile behavior:
- `include_evaluators`: explicit evaluator set for the domain.
- `force_full_mode`: enables full-mode evaluator set automatically.
- `required_status`: per-evaluator status policy (`pass`, `pass_or_partial`, `present`).
- Runner output includes `profile` and `profile_policy` (violations force `overall_status = fail`).

**Exit Codes**:
- `0`: All evaluators passed
- `10`: One or more evaluators failed
- `2`: Runtime error (invalid args, missing files)

**Output Format** (`eval_result_{query_id}.json`):
```json
{
    "query_id": "verify_001",
    "timestamp": "2026-01-08T15:30:00",
    "evaluators": {
        "data_integrity": { "status": "pass", ... },
        "completion_rate": { "status": "pass", ... }
    },
    "overall_status": "pass"
}
```

---

## CI Integration

Evaluators are integrated into GitHub Actions via `.github/workflows/ci-quality.yml`.

**Workflow Steps**:
1. **Compile Check**: Validates Python syntax
2. **Dependency Check**: `pip check` for conflicts
3. **Tests + Coverage**: `pytest --cov=src --cov=eval`
4. **Security Scans**: `pip-audit` + `bandit` (baseline, non-blocking)
5. **Type Checking**: `mypy --strict` on core modules (baseline, non-blocking)

**Trigger Conditions**:
- Push to `main` or `feat/**` branches
- Pull requests to `main`

**Artifacts**:
- `coverage-report` (coverage.xml)
- `test-results` (.pytest_cache/)

**Non-Blocking Gates** (warn but don't fail):
- Security scan findings
- Type check issues
- Coverage below threshold

---

## Best Practices

### Adding New Evaluators

1. **Implement callable protocol**:
```python
class MyEvaluator:
    def __call__(self, *, query_id: str, output_dir: Path, **kwargs) -> dict:
        return {
            "query_id": query_id,
            "status": "pass",  # or "partial" or "fail"
            "reason": "Explanation here",
            # ... custom metrics ...
        }
```

2. **Register in `eval/evaluators/__init__.py`**:
```python
from .my_evaluator import MyEvaluator

__all__ = [..., "MyEvaluator"]
```

3. **Add to runner** (`eval/run_evaluators.py`):
```python
evaluators = [
    ...
    ("my_evaluator", MyEvaluator()),
]
```

4. **Write smoke test** (`tests/test_evaluators_smoke.py`):
```python
def test_my_evaluator_smoke(tmp_path: Path):
    evaluator = MyEvaluator()
    result = evaluator(query_id="test_001", output_dir=tmp_path)
    assert result["status"] in ("pass", "partial", "fail")
```

### Interpreting Results

**Status Progression**:
- `pass` → All checks passed, no action needed
- `partial` → Non-critical failures, review warnings
- `fail` → Critical failures, investigate immediately

**Common Failure Patterns**:
- **Data Integrity `fail`**: Invalid JSON/CSV → check file generation logic
- **Completion Rate `fail`**: Missing outputs → pipeline interrupted?
- **Step Accuracy `fail`**: Exit code mismatch → error handling bug?
- **Semantic Quality `fail`**: Unclear messaging → improve logging

**Debugging Workflow**:
1. Check `reason` field for high-level explanation
2. Inspect evaluator-specific metrics (e.g., `missing_outputs`)
3. Review original output files in `output_dir`
4. Re-run with `--verbose` for detailed logs

---

## Determinism Testing

**Module**: `tests/test_determinism.py`

Validates reproducibility across multiple runs.

**Test Coverage**:
- **Automation outputs**: Same inputs → same character counts
- **Hash caching**: Same file → same SHA256 (always)
- **Evaluators**: Same inputs → same results (ignoring timestamps)
- **Manifests**: Same artifacts → same manifest structure

**Running Determinism Tests**:
```bash
pytest tests/test_determinism.py -v
```

**Expected Behavior**:
- All 4 tests should pass
- Timestamp normalization removes time-dependent fields before comparison
- Non-deterministic behavior = regression (investigate immediately)

---

## Performance Considerations

**Evaluator Overhead**:
- Core evaluators (Data Integrity + Completion Rate): ~50ms per run
- Full evaluators (+ Step Accuracy + Semantic Quality): ~200ms per run (without AI backend)
- AI backend (Claude Sonnet 4): +2-5s per query (network latency)

**Optimization Tips**:
- Use core mode (`--no-full`) for rapid iteration
- Enable AI backend only for final validation runs
- Cache evaluation results for unchanged outputs

---

## Troubleshooting

### Common Issues

**Issue**: `ImportError: cannot import name 'DataIntegrityEvaluator'`
- **Cause**: Missing import in `eval/evaluators/__init__.py`
- **Fix**: Add evaluator to `__all__` list

**Issue**: Exit code 10 but no clear failure reason
- **Cause**: Evaluator returned invalid status value
- **Fix**: Ensure `status` is exactly `"pass"`, `"partial"`, or `"fail"`

**Issue**: Semantic evaluator always returns fallback heuristics
- **Cause**: Azure OpenAI credentials missing — this is now expected behaviour
- **Note**: Azure subscription is no longer required; fallback heuristics are the primary scoring method

**Issue**: CI workflow times out during type checking
- **Cause**: `mypy` analyzing too many files
- **Fix**: Limit `mypy` to specific modules (already configured in `ci-quality.yml`)

---

## References

- [AGENTS.md](../AGENTS.md) - Agent architecture overview
- [ERROR_HANDLING.md](../ERROR_HANDLING.md) - Exit codes and error categories
- [TRACING.md](../TRACING.md) - Observability integration
- [CI Quality Workflow](../.github/workflows/ci-quality.yml) - GitHub Actions configuration

---

**Version**: 1.0.0 (January 2026)
**Maintainer**: Vo3lk3r Team
**Last Updated**: Phase 2 Sprint 2.2
