import asyncio
import logging
import os

from eval.evaluators.completion_rate import CompletionRateEvaluator
from eval.evaluators.semantic_quality import SemanticQualityEvaluator

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_evaluators_with_mesh():
    print("--- Testing Evaluators with EvalMesh Integration ---")

    # Enable mesh submission
    os.environ["VO3LK3R_SUBMIT_TO_MESH"] = "1"

    # 1. Test CompletionRateEvaluator
    print("\n1. Testing CompletionRateEvaluator:")
    cr_eval = CompletionRateEvaluator()

    # Create dummy artifacts
    from pathlib import Path

    output_dir = Path("output/test_cr")
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "report.pdf").write_text("dummy pdf")
    (output_dir / "data.json").write_text("{}")

    # Simulate a successful pipeline (100% completion)
    # query_id: test_cr_001
    # threshold: 0.70 (default)
    # expected: pass (1.0)
    result_cr = cr_eval(
        query_id="test_cr_001", expected_outputs=["report.pdf", "data.json"], output_dir=output_dir, submit_to_mesh=True
    )
    print(f"Completion Rate Result: {result_cr}")
    assert result_cr["status"] == "pass"
    assert result_cr["completion_rate"] == 1.0

    # 2. Test SemanticQualityEvaluator
    print("\n2. Testing SemanticQualityEvaluator (Fallback Mode):")
    sq_eval = SemanticQualityEvaluator()

    # Simulate a failure with a meaningful error message
    # query_id: test_sq_001
    # exit_code: 1
    # status: failed
    # error_category: CONFIG
    # expected: 0.70 (with fix)
    result_sq = sq_eval(
        query_id="test_sq_001",
        exit_code=1,
        status="failed",
        output_sample="Configuration error: venv path not found in config.json",
        error_category="CONFIG",
        submit_to_mesh=True,
    )
    print(f"Semantic Quality Result: {result_sq}")
    assert result_sq["status"] == "pass"
    assert result_sq["score"] >= 0.70

    # 3. Verify Mesh Data
    print("\n3. Verifying Mesh Data:")
    from src.governance.eval_mesh import get_eval_mesh

    mesh = get_eval_mesh()

    # Wait a bit for async submissions to complete (if any)
    await asyncio.sleep(1)

    import json
    from pathlib import Path

    evals_file = Path("data/eval_mesh/evaluations.json")
    if evals_file.exists():
        evals = json.loads(evals_file.read_text())
        print(f"Found {len(evals)} evaluations in mesh.")
        for e in evals[-2:]:  # Show last two
            print(f"  - {e['evaluator_agent']}: {e['score']} for {e['target_agent']}")
    else:
        print("ERROR: evaluations.json not found!")


if __name__ == "__main__":
    asyncio.run(test_evaluators_with_mesh())
