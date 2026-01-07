# VO3LK3R Evaluation Pack — Workflows API (v2.1)

Targets your REST API execution endpoint:

- POST /workflows/{workflow_id}/execute

This pack collects responses for a set of test queries and produces a basic evaluation report.

## What changed vs v2
- Supports **two-header API key auth**:
  - `x-api-key-id`
  - `x-api-key-secret`
  via env vars `X_API_KEY_ID` and `X_API_KEY_SECRET`
- Added `get_token.ps1` + `token_request.json.template` to mint a JWT via `/auth/token` if your `/execute` requires Bearer.

## Files
- `testcases.jsonl`  – starter dataset (10 queries)
- `collect_workflow_runs.py` – calls your API and writes `runs_raw.jsonl`
- `normalize.py` – maps your API response into a standardized schema for evaluation
- `schema.json` – standardized run schema (JSONL)
- `run_eval.py` – rule-based evaluation + summary stats
- `get_token.ps1` – fetch JWT using API key headers + token_request.json
- `token_request.json.template` – fill required fields for TokenCreateRequest
- `run_all_eval.ps1` – one-command orchestrator for Windows (includes optional auto-token step)
- `requirements_eval.txt` – minimal dependencies

## Quick start (Windows / PowerShell)

### 1) Install deps
```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements_eval.txt
```

### 2) Set API URL
```powershell
$env:API_URL="http://127.0.0.1:8000"
```

### 3) Choose auth strategy

#### Strategy A: API key headers directly (if /execute accepts them)
```powershell
$env:X_API_KEY_ID="..."
$env:X_API_KEY_SECRET="..."
.\run_all_eval.ps1 -WorkflowId wf-001
```

#### Strategy B: Mint JWT first (if /execute requires Bearer)
1) Create token request:
```powershell
Copy-Item .\token_request.json.template .\token_request.json
# edit token_request.json according to openapi TokenCreateRequest schema
```

2) Set API key headers (used to call /auth/token), then mint token:
```powershell
$env:X_API_KEY_ID="..."
$env:X_API_KEY_SECRET="..."
.\get_token.ps1
# sets $env:AUTH_BEARER in the current session
```

3) Run evaluation:
```powershell
.\run_all_eval.ps1 -WorkflowId wf-001
```

## Note about DB disabled
If DB is disabled and `/execute` returns only a `run_id` with results to be fetched later from `/runs/{run_id}`,
evaluation cannot retrieve results. In that case, ensure `/execute` returns the **result payload inline**
(or enable an in-memory run store for tests).
