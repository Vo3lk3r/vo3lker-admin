# Evaluation Framework — VO3LK3R Setup Check

Complete evaluation framework for vo3lkr automation orchestrator using **Azure AI Evaluation SDK**.

## 📋 Framework Overview

This evaluation framework validates three critical aspects of vo3lkr automation:

| Metric | Purpose | Validation |
|--------|---------|-----------|
| **Step Execution Accuracy** | Exit codes & step status correctness | `exit_code == expected` + Step tracking |
| **Data Integrity Verification** | CSV-Schema register coupling | Header match, Column order, Required fields |
| **Pipeline Completion Rate** | Success rate & artifact generation | Artifact count, Step success, Work output |

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r eval/requirements_eval.txt
```

### 2. Run Evaluation

```bash
# Basic evaluation
python eval/evaluation.py

# With custom output directory
python eval/evaluation.py --output my_results

# Verbose mode (debug logging)
python eval/evaluation.py --verbose
```

### 3. View Results

Results are saved in `eval/results/`:
- `evaluation_results.json` — Detailed row-level results from each evaluator
- `evaluation_summary.json` — Aggregated metrics and pass/fail summary
- `evaluation_dataset.jsonl` — Combined query+response dataset (JSONL format)

## 📊 Evaluation Metrics

### Metric 1: Step Execution Accuracy

**Evaluator:** `StepAccuracyEvaluator` (`eval/evaluators/step_accuracy.py`)

**What it validates:**
- ✅ Exit code matches expected value (0=success, 1=critical error, 2=partial success)
- ✅ All expected steps were executed
- ✅ Step status transitions are correct (ok, fail, skip, dryrun)
- ✅ Step-level exit codes match expectations

**Example:**
```json
{
  "query_id": "verify_001",
  "expected_exit_code": 0,
  "actual_exit_code": 0,
  "expected_steps": ["audit", "venv", "deps", "tests", "statepack"],
  "steps_executed": [
    {"name": "audit", "status": "ok", "exit_code": 0},
    {"name": "venv", "status": "ok", "exit_code": 0},
    ...
  ]
}
```

**Output:**
```json
{
  "exit_code_match": true,
  "exit_code_accuracy": 1.0,
  "steps_match_rate": 1.0,
  "overall_accuracy": 1.0,
  "status": "pass"
}
```

---

### Metric 2: Data Integrity Verification

**Evaluator:** `DataIntegrityEvaluator` (`eval/evaluators/data_integrity.py`)

**What it validates:**
- ✅ CSV register header is present and not empty
- ✅ CSV header columns match schema.required fields **exactly**
- ✅ Column order matches schema definition (migrations-safe constraint)
- ✅ All required fields are present

**Why it matters:**
The vo3lkr SSOT (Single Source of Truth) enforces strict CSV-Schema coupling:
- Ensures data backward compatibility (migrations-safe)
- Prevents accidental header corruption
- Validates SSOT registry integrity

**Example:**
```json
{
  "query_id": "csvregister_001",
  "file_to_check": "01_SYSTEM/registers/autopilot_runs.csv",
  "schema_file": "01_SYSTEM/schemas/autopilot_runs.schema.json",
  "validation_results": {
    "header_present": true,
    "schema_required_match": true,
    "column_order_exact": true,
    "all_columns_required": true,
    "columns_found": ["run_id", "started_at", "finished_at", ...]
  }
}
```

**Output:**
```json
{
  "header_present": true,
  "schema_required_match": true,
  "column_order_exact": true,
  "all_columns_required": true,
  "integrity_score": 1.0,
  "status": "pass"
}
```

---

### Metric 3: Pipeline Completion Rate

**Evaluator:** `CompletionRateEvaluator` (`eval/evaluators/completion_rate.py`)

**What it validates:**
- ✅ Pipeline exit code = 0 (success)
- ✅ Steps completed successfully (ok/dryrun status)
- ✅ Artifacts were generated (ingested, built, casepacks)
- ✅ Work was actually done (not NO_INPUTS scenario)

**Example:**
```json
{
  "query_id": "autopilot_001",
  "status": "success",
  "exit_code": 0,
  "counts": {
    "ingested_count": 12,
    "queued_count": 8,
    "built_count": 5,
    "casepacks_count": 1,
    "errors_count": 0
  },
  "steps_executed": [
    {"name": "verify", "status": "ok"},
    {"name": "ingest", "status": "ok"},
    ...
  ],
  "artifacts": [
    {"type": "casepack", "path": "output/casepacks/...zip"},
    {"type": "statepack", "path": "exports/...zip"}
  ]
}
```

**Output:**
```json
{
  "completion_success": true,
  "artifact_generation_rate": 1.0,
  "step_completion_rate": 1.0,
  "work_output_score": 0.67,
  "pipeline_score": 0.83,
  "status": "pass"
}
```

---

## 📁 File Structure

```
eval/
├── queries.json                 # 19 test queries
├── responses.json               # 19 realistic response datasets
├── requirements_eval.txt        # Dependencies
├── evaluation.py                # Main entry point
├── runner.py                    # Evaluation orchestrator
├── evaluators/
│   ├── __init__.py             # Package export
│   ├── step_accuracy.py        # Metric 1 evaluator
│   ├── data_integrity.py       # Metric 2 evaluator
│   └── completion_rate.py      # Metric 3 evaluator
├── results/                     # Generated (output directory)
│   ├── evaluation_results.json
│   ├── evaluation_summary.json
│   └── evaluation_dataset.jsonl
└── README_EVAL.md              # This file
```

---

## 🔍 Test Coverage

**19 Test Scenarios:**

### Command Tests (14)
- `verify_001–003` — Full verify, Smoke test, CI mode
- `autopilot_001–005` — Full pipeline, Content-only, Daily, Case pack, Dry-run
- `audit_001` — Full governance audit
- `bootstrap_001` — System initialization
- `cleanup_001–002` — Cleanup plans
- `doctor_001` — Diagnostics
- `paths_001` — Path resolution

### Data Integrity Tests (5)
- `csvregister_001–002` — CSV header validation
- `ssot_001` — SSOT synchronization
- `blocklist_001` — Input blocklist enforcement
- `manifest_001` — SHA256 manifest generation

---

## 💻 Usage Examples

### Run Complete Evaluation

```bash
python eval/evaluation.py
```

**Output:**
```
2026-01-04 11:30:00 - ... INFO - VO3LK3R EVALUATION FRAMEWORK
...
EVALUATION SUMMARY
============================================================
Total Evaluated:     19
Overall Pass Rate:   89.5%

Metrics Breakdown:
  step_accuracy:
    Pass:    18
    Partial: 1
    Fail:    0
  data_integrity:
    Pass:    5
    Partial: 0
    Fail:    0
  completion_rate:
    Pass:    15
    Partial: 2
    Fail:    2
============================================================
```

### Run with Custom Output Directory

```bash
python eval/evaluation.py --output ~/my_eval_results
```

### Verbose Mode (Debugging)

```bash
python eval/evaluation.py --verbose
```

---

## 📊 Understanding Results

### evaluation_summary.json

```json
{
  "evaluation_timestamp": "1725364200.0",
  "total_evaluated": 19,
  "metrics": {
    "step_accuracy": {
      "pass": 18,
      "partial": 1,
      "fail": 0,
      "avg_score": 0.95
    },
    "data_integrity": {
      "pass": 5,
      "partial": 0,
      "fail": 0,
      "avg_score": 1.0
    },
    "completion_rate": {
      "pass": 15,
      "partial": 2,
      "fail": 2,
      "avg_score": 0.82
    }
  },
  "overall_pass_rate": 0.895,
  "aggregate_metrics": { ... }
}
```

### evaluation_results.json

Contains detailed row-level results from each evaluator:

```json
{
  "rows": [
    {
      "query_id": "verify_001",
      "step_accuracy": {
        "exit_code_match": true,
        "overall_accuracy": 1.0,
        "status": "pass"
      },
      "data_integrity": { ... },
      "completion_rate": { ... }
    },
    ...
  ],
  "metrics": {
    "step_accuracy": { "avg": 0.95, ... },
    "data_integrity": { "avg": 1.0, ... },
    "completion_rate": { "avg": 0.82, ... }
  }
}
```

---

## 🔧 Extending the Framework

### Add Custom Evaluator

1. Create new file in `eval/evaluators/my_evaluator.py`:

```python
class MyEvaluator:
    def __init__(self):
        pass

    def __call__(self, *, field1, field2, **kwargs):
        # Your evaluation logic
        return {"score": 0.85, "status": "pass"}
```

2. Register in `eval/evaluators/__init__.py`:

```python
from .my_evaluator import MyEvaluator

__all__ = [..., "MyEvaluator"]
```

3. Update `eval/runner.py` to use new evaluator

---

## ⚙️ Configuration

### Environment Variables

```bash
# Set output directory
export VO3LK3R_EVAL_OUTPUT=/custom/path

# Enable debug logging
export VO3LK3R_EVAL_DEBUG=1
```

### Azure AI Evaluation SDK Settings

Evaluators use Azure AI Evaluation SDK with default settings. For advanced configuration (e.g., using Azure OpenAI for prompt-based evaluators), update evaluator initialization in `eval/runner.py`.

---

## 🐛 Troubleshooting

### Import Error: `azure.ai.evaluation`

```bash
pip install -r eval/requirements_eval.txt
```

### Missing Data Fields

Ensure `queries.json` and `responses.json` contain all required fields for each evaluator. See examples above.

### JSONL Format Issues

The `runner.py` automatically converts JSON to JSONL (JSON Lines) format required by Azure SDK. Ensure `queries.json` and `responses.json` are valid JSON.

---

## 📝 Best Practices

1. **Always run with clean environment:**
   ```bash
   rm -rf eval/results/
   python eval/evaluation.py
   ```

2. **Archive results:**
   ```bash
   mkdir -p eval/archives/$(date +%Y-%m-%d)
   cp -r eval/results/* eval/archives/$(date +%Y-%m-%d)/
   ```

3. **Review detailed results:**
   - Use `evaluation_results.json` for debugging individual test failures
   - Use `evaluation_summary.json` for high-level pass rate tracking
   - Use `evaluation_dataset.jsonl` to understand data flow through evaluators

4. **Integrate into CI/CD:**
   ```bash
   # In .github/workflows/evaluation.yml
   - name: Run Evaluation
     run: |
       python eval/evaluation.py --output eval/results
       echo "Pass Rate: $(jq .overall_pass_rate eval/results/evaluation_summary.json)"
   ```

---

## 📖 References

- **Azure AI Evaluation SDK:** [Documentation](https://learn.microsoft.com/en-us/azure/ai-services/evaluation/)
- **VO3LK3R Project:** See [.github/copilot-instructions.md](.github/copilot-instructions.md)
- **Automation Details:** See [README.md](README.md)

---

**Last Updated:** 2026-01-04
**Framework Version:** 1.0.0
**Status:** ✅ Production Ready
