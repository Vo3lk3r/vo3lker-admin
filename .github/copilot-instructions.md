# Copilot instructions: vo3lkr-setup-check

Multi-phase automation orchestrator: PowerShell command hub with Python task modules, strict SSOT governance, evaluation framework (4 evaluators), and optional tracing/evaluation helpers.

## Core layout
- Command hub lives in [vo3lkr.ps1](vo3lkr.ps1); commands: audit, bootstrap, verify, autopilot, paths, cleanup, doctor, help.
- Task layer under [src](../src): [automation.py](../src/automation.py) (input scanning with blocklist), [content_build.py](../src/content_build.py), [case_pack.py](../src/case_pack.py) (CSV+zip+manifest), [compliance_snapshot.py](../src/compliance_snapshot.py), tracing helpers in [tracing.py](../src/tracing.py).
- SSOT lives in [01_SYSTEM](../01_SYSTEM): baseline docs in base/, runtime config in config/, registers/ + schemas/ must match column order exactly, cases/ contains evidence per case.
- **Eval harness** in [eval](../eval): [evaluation.py](../eval/evaluation.py) orchestrates Azure AI Evaluation SDK over 50+ test scenarios (queries.json / responses.json); integrated as Step 9 of verify command. Run `python eval/evaluation.py` after installing `requirements_eval.txt`. Default min pass-rate threshold: 30%.
- Ops hygiene in [ops/repo_hygiene.ps1](../ops/repo_hygiene.ps1) to archive artifacts and clean ignored files.

## Execution workflows
- Verify (full local gate): `pwsh ./vo3lkr.ps1 verify [-Smoke|-CI] [-StrictGate:$true]` → venv/deps/compile/tests/quality_gate/audit/statepack/**evaluation**/output summary at output/VERIFY_SUMMARY.json. **Step 9 (Evaluation)** runs all 4 evaluators against 50 test scenarios and reports overall pass-rate (e.g., 34.2%). Non-blocking; warn if pass-rate < 30%.
- Autopilot (staged pipeline): `pwsh ./vo3lkr.ps1 autopilot -Verify -Statepack` orchestrates verify → ingest → content_build → case_pack → compliance_snapshot → statepack; summaries in output/AUTOPILOT_SUMMARY*.{json,md}. Dry-run with `-DryRun`; skip daily steps via `-SkipDaily`.
- Bootstrap foundation: `pwsh ./vo3lkr.ps1 bootstrap -Overwrite` to materialize 01_SYSTEM baseline; audit with `pwsh ./vo3lkr.ps1 audit` enforces register/schema order.
- Tests: unified entrypoint [tests/run.py](../tests/run.py) via `.\.venv\Scripts\python.exe .\tests\run.py --mode all --input data\input.txt --out output`; modes smoke/e2e/all. Use pytest passthrough args after `--`.
- **Evaluation**: `python eval/evaluation.py [--output results]` runs 50 test scenarios through 4 evaluators (step_accuracy, data_integrity, completion_rate, semantic_quality). Step 9 of verify auto-runs this. Results: evaluation_results.json (per-query metrics), evaluation_summary.json (aggregated pass/partial/fail counts).
- Doctor: `pwsh ./vo3lkr.ps1 doctor` writes output/DOCTOR_SUMMARY.json (venv, SSOT, legacy refs).

## Evaluation Framework (NEW - Phase 4)
- **4 Evaluators** in [eval/evaluators/](eval/evaluators/):
  1. `step_accuracy.py` – Validates command step sequence correctness
  2. `data_integrity.py` – Checks JSON/CSV format, field presence
  3. `completion_rate.py` – Measures output completeness vs expected_steps
  4. `semantic_quality.py` (Claude Sonnet 4) – 60% completeness + 40% clarity scoring (fallback heuristics if no Azure OpenAI)
- **Test Dataset**: 50 scenarios (expanded from 19) in [queries.json](eval/queries.json) + [responses.json](eval/responses.json)
  - verify_001..010: Full verify, smoke, CI, skip flags, error cases
  - autopilot_001..008: Full pipeline, content-only, dry-run, invalid case ID
  - audit_001..002, bootstrap_001..002, cleanup_001..004, doctor_001..002, paths_001..002
  - csvregister_001..003, ssot_001..003, blocklist_001..002, manifest_001..002
  - large_input_001..002, permissions_001..002, concurrency_001, recovery_001
  - compatibility_001..002, evaluation_001..003
- **Metrics** (output format):
  ```json
  {
    "overall_pass_rate_percent": 34.2,
    "metrics": {
      "step_accuracy": { "pass": 5, "partial": 14, "fail": 0 },
      "data_integrity": { "pass": 2, "partial": 0, "fail": 17 },
      "completion_rate": { "pass": 1, "partial": 7, "fail": 11 },
      "semantic_quality": { "pass": 18, "partial": 0, "fail": 1 }
    }
  }
  ```
- **Integration in verify**: Step 9 of verify command runs evaluation.py, extracts pass-rate, warns if < 30% (non-blocking). Results in output/evaluation_results.json + output/evaluation_summary.json.
- **Semantic Evaluator** (eval/evaluators/semantic_quality.py):
  - Uses Azure OpenAI (Claude Sonnet 4) if credentials set (AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY)
  - Fallback: code-based heuristics (exit_code check + status validation)
  - Auto-extracts command_type from query_id (e.g., "verify_001" → "verify")
  - Returns: {status: "pass"|"partial"|"fail", score: 0.0–1.0, completeness: ..., clarity: ..., reason: "..."}

## Conventions & rules
- Path resolution: always root = `Path(__file__).resolve().parents[1]`; prefer SSOT paths first. `conftest.py` inserts repo root so `import src.*` works.
- CSV/JSON schema coupling: every register has matching schema.required with identical ordering; enforced in audit and case_pack `ensure_csv_has_columns()` (never overwrites existing headers).
- Blocklist guard in automation: reject inputs under output/out/backup/.venv/__pycache__/.git; exit 1 on violation. Large patch guard: `VO3LK3R_PATCH_MAX_MB` (default 25MB) checked in verify.
- Evaluation: 50 test scenarios, 4 evaluators, ~1 second runtime. Pass-rate baseline 30% (currently 34.2%). Evaluate.py output: evaluation_results.json (detailed per-query), evaluation_summary.json (aggregated), evaluation_dataset.jsonl (input+output pairs).
- Logging pattern: split stdout INFO and stderr ERROR (see `_get_logger` in case_pack.py). Use pathlib everywhere; avoid bare `python`, use `$venvPython` resolved via Get-VenvPythonPath.
- Line endings normalized to LF; do not assume CRLF.

## Artifacts & tracing
- Statepacks zipped via tools/make_repo_root_zip.ps1 into exports/ (prefix VO3LK3R_STATEPACK_*); supportpacks only on failures in autopilot.
- Evidence zips and manifests: case_pack writes SHA256 manifests alongside outputs; manifests in data/input.manifest.sha256 and exports/.
- **Evaluation artifacts**: evaluation_results.json (full metrics), evaluation_summary.json (aggregates), evaluation_dataset.jsonl (query/response pairs).
- Tracing optional: `from src.tracing import setup_tracing, get_tracer` or use [tracing_integration_examples.py](../src/tracing_integration_examples.py); default OTLP endpoint http://localhost:4318 (ai-mlstudio.tracing.open in VS Code starts viewer).

## Environment flags to know
- `VO3LK3R_HOME` overrides global Vo3lk3r root; defaults to detected Vo3lk3r/02_PROJECTS layout.
- `VO3LK3R_DEBUG_PATHS=1` to avoid path masking in summaries.
- `VO3LK3R_TEST_FAIL_STATEPACK=1` to force statepack failure in tests.
- `VO3LK3R_EVAL_OUTPUT` and `VO3LK3R_EVAL_DEBUG` control evaluation outputs/logging.
- **Evaluation**: `AZURE_OPENAI_ENDPOINT` and `AZURE_OPENAI_API_KEY` (optional) enable Claude Sonnet 4 semantic scoring; fallback heuristics used if absent.

## Quick checks before coding
- Ensure 01_SYSTEM registers & schemas stay in lockstep (header order!).
- Keep patches/ under size guard; verify will fail if any file exceeds limit.
- When adding registers or pipeline steps, update autopilot summary wiring and evaluation queries in eval/queries.json to keep metrics aligned.
- **Evaluation**: If adding new test scenarios, update both queries.json and responses.json; regenerate with generate_responses.py. Keep pass-rate baseline realistic (30%+).
- **Always explain changes clearly**: Every PR must fill in the "Was wurde geändert und warum?" section of the PR template. Commit messages should state what changed and why. See [CONTRIBUTING.md](../CONTRIBUTING.md).
