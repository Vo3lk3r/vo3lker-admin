# CODEX_QUEUE

- P0-000 Unexpected modified files after commit
  - Evidence: git status -sb -uno shows M src/agents/__init__.py, M src/mcp_server.py, M src/agents/neural_sync.py, M src/agents/sub_swarm_manager.py, M tests/conftest.py
  - Plan: confirm whether to keep/commit these files before proceeding
- P0-001 Duplicate agent registration does not raise ValueError
  - Evidence: pytest tests\agents\test_multi_agent_orchestration.py -q => FAILED: DID NOT RAISE ValueError
  - Plan: inspect src/agent_orchestrator.py register_agent; align behavior with test or update test expectations
- P0-002 Full pytest suite still failing (pre-fix run had many E errors)
  - Evidence: pytest -q => many E entries before crash; needs re-run post-fix
  - Plan: re-run full pytest; triage first failing error and fix iteratively
- P1-003 Ruff reports 679 lint errors across src/tests
  - Evidence: python -m ruff check src tests => 679 errors
  - Plan: decide blocking scope; apply targeted fixes or ruff --fix on agreed areas
- P1-004 Mypy blocked by Python version mismatch
  - Evidence: python -m mypy src => requires Python 3.12 (syntax error in scikit-learn.py)
  - Plan: run mypy with 3.12 venv or adjust mypy config/exclusions
- P2-005 Testing guide counts outdated
  - Evidence: docs/TESTING.md says 89 tests; pytest collected 562
  - Plan: refresh counts after test baseline stabilizes
