# VO3LK3R Evaluation Pack — Workflows API (v2)

Targets your REST API execution endpoint:

- POST /workflows/{workflow_id}/execute

This pack collects responses for a set of test queries and produces a basic evaluation report.

## Files
- `testcases.jsonl`  – starter dataset (10 queries)
- `collect_workflow_runs.py` – calls your API and writes `runs_raw.jsonl`
- `normalize.py` – maps your API response into a standardized schema for evaluation
- `schema.json` – standardized run schema (JSONL)
- `run_eval.py` – rule-based evaluation + summary stats
- `run_all_eval.ps1` – one-command orchestrator for Windows
- `requirements_eval.txt` – minimal dependencies

## Quick start (Windows / PowerShell)
1) Install deps:
```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements_eval.txt
```

2) Set API URL + auth (if required):
```powershell
$env:API_URL="http://127.0.0.1:8000"

# If your /workflows/... requires Bearer token:
$env:AUTH_BEARER="PASTE_TOKEN_HERE"
```

3) Run everything:
```powershell
.\run_all_eval.ps1 -WorkflowId wf-001
```

## Auth options
- Bearer token via env: `AUTH_BEARER`
- Custom header via env: `AUTH_HEADER_NAME` and `AUTH_HEADER_VALUE`

## Note about DB disabled
If DB is disabled and `/execute` returns only a `run_id` with results to be fetched later from `/runs/{run_id}`,
evaluation cannot retrieve results. In that case, ensure `/execute` returns the **result payload inline**
(or enable an in-memory run store for tests).
