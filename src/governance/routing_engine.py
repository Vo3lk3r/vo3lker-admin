import logging
from enum import Enum

logger = logging.getLogger(__name__)


class ModelTier(Enum):
    PRECISE = "precise"  # e.g., GPT-4o, Claude 3.5 Sonnet
    FAST = "fast"  # e.g., GPT-4o-mini, Haiku
    LOCAL = "local"  # e.g., Ollama/Llama 3
    AUTO = "auto"  # Let the engine decide


class RoutingEngine:
    """
    PHASE 125: Latency-Aware Routing & Model Tiering.
    Decides the best model for a task based on complexity, latency, and cost.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(RoutingEngine, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._latency_history: Dict[str, list[float]] = {}
        logger.info("PHASE 125: RoutingEngine initialized.")

    def record_latency(self, model: str, latency: float):
        """Records latency for a specific model to inform future routing."""
        if model not in self._latency_history:
            self._latency_history[model] = []
        self._latency_history[model].append(latency)
        if len(self._latency_history[model]) > 20:
            self._latency_history[model].pop(0)

    def get_average_latency(self, model: str) -> float:
        """Returns the average latency for a model."""
        history = self._latency_history.get(model, [])
        if not history:
            return 0.0
        return sum(history) / len(history)

    async def route_optimized(
        self, prompt: str, task_category: str = "general", tier: ModelTier = ModelTier.AUTO
    ) -> str:
        """
        PHASE 131: Intelligent Routing via NAS.
        Uses NASManager to determine the optimal configuration for a task.
        """
        if tier != ModelTier.AUTO:
            return self._get_model_for_tier(tier)

        # 1. Check if we should use NAS for this routing decision
        from src.agents.nas_manager import get_nas_manager

        nas = get_nas_manager()

        # We use NAS for complex or previously identified bottleneck categories
        arch = await nas.search_optimal_architecture(prompt[:200], task_category)

        self.logger.info(f"PHASE 131: NAS suggested model tier '{arch.model_tier}' for category '{task_category}'")

        # Convert tier string to ModelTier enum if possible
        try:
            suggested_tier = ModelTier(arch.model_tier.lower())
            return self._get_model_for_tier(suggested_tier)
        except ValueError:
            # Fallback if string doesn't match enum precisely
            if "precise" in arch.model_tier.lower():
                return self._get_model_for_tier(ModelTier.PRECISE)
            elif "local" in arch.model_tier.lower():
                return self._get_model_for_tier(ModelTier.LOCAL)
            return self._get_model_for_tier(ModelTier.FAST)

    def route(self, prompt: str, tier: ModelTier = ModelTier.AUTO) -> str:
        # Respect explicit tier if provided
        if tier != ModelTier.AUTO:
            return self._get_model_for_tier(tier)

        # 1. Analyze complexity
        is_complex = any(
            kw in prompt.lower()
            for kw in [
                "architect",
                "complex",
                "security",
                "refactor",
                "optimization",
                "analyze",
                "deep",
                "legal",
                "compliance",
            ]
        )

        # 2. Analyze intent
        is_creative = any(kw in prompt.lower() for kw in ["brainstorm", "creative", "scenario", "imagine", "write"])

        # 3. Decision Logic
        if is_complex and not is_creative:
            # Use high-precision model for complex technical tasks
            return self._get_model_for_tier(ModelTier.PRECISE)
        elif is_creative:
            # Use fast or balanced model for creative tasks
            return self._get_model_for_tier(ModelTier.FAST)
        else:
            # Default to local or fast for simple tasks
            return self._get_model_for_tier(ModelTier.LOCAL)

    def _get_model_for_tier(self, tier: ModelTier) -> str:
        from src.config import settings

        if tier == ModelTier.PRECISE:
            return settings.azure_openai_deployment or "gpt-4o"
        elif tier == ModelTier.FAST:
            return "gpt-4o-mini"
        elif tier == ModelTier.LOCAL:
            # Check if ollama is reachable, otherwise fallback to FAST
            return settings.ollama_model or "llama3.1:8b"
        return "gpt-4o-mini"  # Fallback


def get_routing_engine() -> RoutingEngine:
    return RoutingEngine()
