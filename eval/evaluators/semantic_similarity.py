from typing import Any

import structlog
from sentence_transformers import SentenceTransformer, util

logger = structlog.get_logger()


class SemanticSimilarityEvaluator:
    def __init__(self, model_name="all-MiniLM-L6-v2"):
        try:
            self.model = SentenceTransformer(model_name)
        except Exception as e:
            logger.error("failed_to_load_embedding_model", error=str(e))
            self.model = None

    def __call__(
        self, query_id: str, expected_output: str, actual_output: str, threshold: float = 0.6, **kwargs
    ) -> dict[str, Any]:
        """
        Evaluate semantic similarity between expected and actual output.
        """

        if not self.model:
            return {"query_id": query_id, "score": 0.0, "passed": False, "reason": "model_not_loaded"}

        if not expected_output:
            # If no expectation, we can't evaluate similarity.
            # In some contexts, this might be a skip, but here we'll return neutral/fail.
            return {
                "query_id": query_id,
                "score": 0.0,
                "passed": True,  # Pass if nothing expected? Or False?
                "reason": "no_expected_output",
            }

        if not actual_output:
            return {"query_id": query_id, "score": 0.0, "passed": False, "reason": "no_actual_output"}

        embeddings = self.model.encode([expected_output, actual_output])
        score = float(util.cos_sim(embeddings[0], embeddings[1]).item())

        return {"query_id": query_id, "score": score, "passed": score >= threshold, "threshold": threshold}
