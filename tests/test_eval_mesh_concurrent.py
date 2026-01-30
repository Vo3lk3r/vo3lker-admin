import asyncio
import json

import pytest

from src.governance.eval_mesh import EvaluationMesh


@pytest.mark.asyncio
async def test_concurrent_evaluations_have_unique_ids():
    mesh = EvaluationMesh()

    # Submit 10 evaluations concurrently
    tasks = [mesh.submit_evaluation(f"agent_{i}", "eval", 0.8 + i * 0.01, "feedback") for i in range(10)]
    await asyncio.gather(*tasks)

    # Read from file and verify all unique
    evals_file = mesh.eval_dir / "evaluations.json"
    if evals_file.exists():
        evals = json.loads(evals_file.read_text(encoding="utf-8"))
        ids = [e.get("eval_id") for e in evals]

        # Filter for just the ones we added (since file persists)
        # Actually easier to just check uniqueness of the last 10
        recent_ids = ids[-10:]
        assert len(recent_ids) == 10
        assert len(set(recent_ids)) == 10  # All unique!
    else:
        pytest.fail("evaluations.json was not created")
