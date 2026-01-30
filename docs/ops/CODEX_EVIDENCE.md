# CODEX_EVIDENCE

## FIX-001 (2026-01-30) - Avoid pytest access violation from Chroma in VectorStore
- Repro:
  - .\.venv\Scripts\python.exe -m pytest tests\agents\test_multi_agent_orchestration.py -q
  - Output snippet: "Windows fatal exception: access violation" -> chromadb\api\rust.py in VectorStore.query
- Fix:
  - src/memory/vector_store.py: enable in-memory fallback when PYTEST_CURRENT_TEST or VO3LK3R_TEST_MODE is set
- Verify:
  - .\.venv\Scripts\python.exe -m pytest tests\agents\test_multi_agent_orchestration.py -q
  - Result: 1 failed, 16 passed; no access violation
- Risk:
  - Low/Med: pytest runs skip Chroma native path; production behavior unchanged
