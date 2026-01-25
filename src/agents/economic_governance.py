"""
Phase 80: Swarm-based Autonomous Economic Governance.
Manages budgets, tracks costs, and enforces financial guardrails for swarms.
"""

from dataclasses import dataclass, field
from datetime import datetime

import structlog

from src.shared_state import get_shared_state_manager

logger = structlog.get_logger(__name__)


@dataclass
class SwarmBudget:
    swarm_id: str
    total_budget: float
    spent: float = 0.0
    currency: str = "USD"
    last_transaction: str = field(default_factory=lambda: datetime.now().isoformat())


class EconomicEngine:
    """
    Engine for autonomous economic governance and budget management.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self.state_manager = get_shared_state_manager()
        self.budgets: dict[str, SwarmBudget] = {}
        self._initialized = True
        logger.info("EconomicEngine (Phase 80) initialized.")

    async def allocate_budget(self, swarm_id: str, amount: float):
        """Allocate a budget to a specific swarm."""
        self.budgets[swarm_id] = SwarmBudget(swarm_id, amount)
        logger.info(f"PHASE 80: Allocated budget of {amount} to swarm '{swarm_id}'")

        await self.state_manager.set(
            f"economic:budget:{swarm_id}", {"total": amount, "spent": 0.0, "timestamp": datetime.now().isoformat()}
        )

    async def record_transaction(self, swarm_id: str, cost: float):
        """Record a cost transaction for a swarm and check limits."""
        if swarm_id not in self.budgets:
            logger.warning(f"PHASE 80: No budget found for swarm '{swarm_id}'. Recording anyway.")
            self.budgets[swarm_id] = SwarmBudget(swarm_id, 0.0)

        budget = self.budgets[swarm_id]
        budget.spent += cost
        budget.last_transaction = datetime.now().isoformat()

        usage_pct = (budget.spent / budget.total_budget * 100) if budget.total_budget > 0 else 0

        logger.info(
            f"PHASE 80: Transaction for '{swarm_id}': -{cost:.4f}. Total spent: {budget.spent:.4f} ({usage_pct:.1f}%)"
        )

        if usage_pct > 90:
            logger.error(f"PHASE 80: CRITICAL BUDGET LIMIT REACHED for swarm '{swarm_id}' ({usage_pct:.1f}%)")
            await self.state_manager.set(f"economic:alert:{swarm_id}", "CRITICAL_BUDGET")

    async def is_authorized(self, swarm_id: str, estimated_cost: float) -> bool:
        """Check if a swarm has enough budget for a planned operation."""
        if swarm_id not in self.budgets:
            return True  # Default to allowed if no budget set

        budget = self.budgets[swarm_id]
        return (budget.spent + estimated_cost) <= budget.total_budget


def get_economic_engine() -> EconomicEngine:
    return EconomicEngine()
