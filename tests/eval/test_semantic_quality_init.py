import os
import unittest
from unittest.mock import patch

from eval.evaluators.semantic_quality import SemanticQualityEvaluator


class TestSemanticQualityInit(unittest.TestCase):
    def setUp(self):
        self.env_patcher = patch.dict(
            os.environ, {"AZURE_OPENAI_ENDPOINT": "https://test.openai.azure.com/", "AZURE_OPENAI_API_KEY": "test-key"}
        )
        self.env_patcher.start()

    def tearDown(self):
        self.env_patcher.stop()

    def test_init_success(self):
        """Test successful initialization."""
        with patch("eval.evaluators.semantic_quality.LLMClient") as mock_llm_cls:
            evaluator = SemanticQualityEvaluator()
            self.assertIsNotNone(evaluator.llm)
            mock_llm_cls.assert_called_once()

    def test_score_with_claude_success(self):
        """Test successful scoring via LLM."""
        with (
            patch("eval.evaluators.semantic_quality.LLMClient") as mock_llm_cls,
            patch("eval.evaluators.semantic_quality.SemanticCache"),
        ):
            mock_llm = mock_llm_cls.return_value
            mock_llm.is_available.return_value = True
            mock_response = {
                "content": '{"completeness": 80, "clarity": 90}',
                "usage": {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20},
            }
            mock_llm.generate.return_value = mock_response
            mock_llm.generate_sync.return_value = mock_response

            evaluator = SemanticQualityEvaluator()
            # Force cache to None to skip cache check
            evaluator.cache = None

            result = evaluator._score_with_claude("test_id", "verify", 0, "success", "output")

            self.assertEqual(result["completeness"], 0.8)
            self.assertEqual(result["clarity"], 0.9)
            mock_llm.generate_sync.assert_called_once()

    def test_score_fallback_when_llm_unavailable(self):
        """Test fallback when LLM is reported unavailable."""
        with patch("eval.evaluators.semantic_quality.LLMClient") as mock_llm_cls:
            mock_llm = mock_llm_cls.return_value
            mock_llm.is_available.return_value = False

            evaluator = SemanticQualityEvaluator()
            evaluator.cache = None

            result = evaluator._score_with_claude("test_id", "verify", 0, "success", "output")

            # Fallback should return heuristic based scores (likely > 0 for success)
            self.assertIn("completeness", result)
            self.assertIn("clarity", result)
            # Verify it didn't call generate
            mock_llm.generate.assert_not_called()

    def test_score_fallback_on_exception(self):
        """Test fallback when LLM raises exception."""
        with patch("eval.evaluators.semantic_quality.LLMClient") as mock_llm_cls:
            mock_llm = mock_llm_cls.return_value
            mock_llm.is_available.return_value = True
            mock_llm.generate_sync.side_effect = Exception("API Error")

            evaluator = SemanticQualityEvaluator()
            evaluator.cache = None

            result = evaluator._score_with_claude("test_id", "verify", 0, "success", "output")

            # Should use fallback
            self.assertIn("completeness", result)
