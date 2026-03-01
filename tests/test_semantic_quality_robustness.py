"""Robustness tests for SemanticQualityEvaluator."""

from __future__ import annotations

from eval.evaluators.semantic_quality import SemanticQualityEvaluator


def test_fallback_scoring_is_deterministic_for_same_input():
    evaluator = SemanticQualityEvaluator()
    evaluator.client = None

    args = {
        "query_id": "verify_001",
        "exit_code": 0,
        "status": "success",
        "command_type": "verify",
        "output_sample": "Everything completed successfully.",
    }
    result1 = evaluator(**args)
    result2 = evaluator(**args)

    assert result1 == result2
    assert result1["status"] in ("pass", "partial", "fail")
    assert 0.0 <= result1["score"] <= 1.0


def test_error_category_adjustment_affects_scores_in_expected_direction():
    evaluator = SemanticQualityEvaluator()
    evaluator.client = None

    base = evaluator(
        query_id="verify_002",
        exit_code=1,
        status="failed",
        output_sample="Error: file not found",
        command_type="verify",
    )
    io_adjusted = evaluator(
        query_id="verify_002",
        exit_code=1,
        status="failed",
        output_sample="Error: file not found",
        command_type="verify",
        error_category="IO",
    )
    compliance_adjusted = evaluator(
        query_id="verify_002",
        exit_code=1,
        status="failed",
        output_sample="Policy violation",
        command_type="verify",
        error_category="COMPLIANCE",
    )

    assert io_adjusted["completeness"] <= base["completeness"]
    assert compliance_adjusted["clarity"] >= base["clarity"]


def test_parse_model_response_json_handles_fenced_and_wrapped_json():
    evaluator = SemanticQualityEvaluator()

    fenced = """```json
{"completeness": 82, "clarity": 91, "reason": "ok"}
```"""
    wrapped = 'Result:\n{"completeness": 75, "clarity": 80, "reason": "wrapped"}\nDone.'

    parsed_fenced = evaluator._parse_model_response_json(fenced)
    parsed_wrapped = evaluator._parse_model_response_json(wrapped)

    assert parsed_fenced["completeness"] == 82
    assert parsed_wrapped["clarity"] == 80


def test_ai_and_fallback_paths_return_consistent_result_shape():
    evaluator = SemanticQualityEvaluator()

    fallback_result = evaluator(
        query_id="verify_003",
        exit_code=0,
        status="success",
        output_sample="All checks passed.",
        command_type="verify",
    )

    class _MockChoice:
        def __init__(self, content: str):
            self.message = type("Message", (), {"content": content})()

    class _MockResponse:
        def __init__(self, content: str):
            self.choices = [_MockChoice(content)]
            self.usage = type(
                "Usage",
                (),
                {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
            )()

    class _MockCompletions:
        @staticmethod
        def create(**kwargs):
            return _MockResponse('{"completeness": 90, "clarity": 90, "reason": "mock"}')

    class _MockChat:
        completions = _MockCompletions()

    class _MockClient:
        chat = _MockChat()

    evaluator.client = _MockClient()
    ai_result = evaluator(
        query_id="verify_003",
        exit_code=0,
        status="success",
        output_sample="All checks passed.",
        command_type="verify",
    )

    expected_keys = {"status", "score", "completeness", "clarity", "reason", "error_category"}
    assert expected_keys.issubset(set(fallback_result.keys()))
    assert expected_keys.issubset(set(ai_result.keys()))
    assert 0.0 <= fallback_result["score"] <= 1.0
    assert 0.0 <= ai_result["score"] <= 1.0

