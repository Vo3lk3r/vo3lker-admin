import logging
import statistics
from typing import Any

from src.agents.resource_forecasting import ResourceForecastingEngine
from src.cost_control import get_token_budget
from src.governance.eval_mesh import get_eval_mesh
from src.governance.reputation import get_reputation_system

logger = logging.getLogger(__name__)


class ResourceArbitrageEngine:
    """
    PHASE 128: Predictive Resource Arbitrage.
    Dynamically allocates resources between agents based on predicted demand,
    reputation scores, and peer evaluations.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ResourceArbitrageEngine, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self.token_budget = get_token_budget()
        self.forecasting = ResourceForecastingEngine()
        self.agent_budgets: dict[str, float] = {}
        self.usage_history: dict[str, list[float]] = {}
        self.reputation = get_reputation_system()
        self.eval_mesh = get_eval_mesh()
        logger.info(
            "PHASE 128: ResourceArbitrageEngine (Synced with TokenBudgetManager & ForecastingEngine) initialized."
        )

    def register_agent(self, agent_name: str, initial_budget: float):
        if agent_name not in self.agent_budgets:
            self.agent_budgets[agent_name] = initial_budget
            self.usage_history[agent_name] = []
            logger.debug(f"PHASE 128: Registered {agent_name} with budget {initial_budget}")

    async def record_usage(self, agent_name: str, amount: float):
        """Records usage and updates forecasting engine."""
        if agent_name in self.agent_budgets:
            self.agent_budgets[agent_name] -= amount
            self.usage_history[agent_name].append(amount)

            # Sync with global budget
            self.token_budget.consume(int(amount))

            # Update Phase 74 Forecasting Engine
            # We map agent_name to a swarm_id context if possible, or use agent_name as swarm_id
            await self.forecasting.record_usage(swarm_id=agent_name, cpu=0.1, tokens=int(amount))

            if len(self.usage_history[agent_name]) > 20:
                self.usage_history[agent_name].pop(0)

    async def predict_demand(self, agent_name: str) -> float:
        """Uses Phase 74 ResourceForecastingEngine for more accurate prediction."""
        forecast = await self.forecasting.generate_forecast(agent_name)
        if forecast:
            return float(forecast.predicted_tokens)

        # Fallback to simple logic if no forecast available
        history = self.usage_history.get(agent_name, [])
        if not history:
            return 10.0
        return statistics.mean(history[-5:]) * 1.2 if history else 10.0

    async def request_budget(self, agent_name: str, amount: float) -> bool:
        """Agent proactively requests more budget."""
        logger.info(f"PHASE 128: Agent '{agent_name}' requested {amount} additional tokens.")

        # Check if we have excess elsewhere or if the agent is trusted
        trust = self.reputation.get_trust_score(agent_name)
        rep = self.eval_mesh.get_agent_reputation(agent_name)

        # High trust/rep agents get priority
        if trust > 0.8 or rep.get("avg_score", 0.0) > 0.9:
            self.agent_budgets[agent_name] += amount
            logger.info(f"PHASE 128: Request GRANTED for trusted agent '{agent_name}'")
            return True

        # For others, trigger an arbitrage cycle
        await self.arbitrate()
        return self.agent_budgets.get(agent_name, 0.0) >= amount

    async def arbitrate(self):
        """
        Predictive Arbitrage: Moves tokens from 'rich/idle' agents to 'poor/active' agents.
        Considers trust and peer-evaluations for priority.
        """
        logger.info("PHASE 128: Executing Predictive Resource Arbitrage cycle...")

        needs: list[dict[str, Any]] = []
        excess: list[dict[str, Any]] = []

        for agent, budget in self.agent_budgets.items():
            prediction = await self.predict_demand(agent)
            trust = self.reputation.get_trust_score(agent)

            if budget < prediction:
                needs.append({"name": agent, "amount": prediction - budget, "priority": trust * 100})
            elif budget > (prediction * 3) and budget > 50:
                excess.append({"name": agent, "amount": budget - (prediction * 1.5)})

        # Sort needs by priority (trust)
        needs.sort(key=lambda x: x["priority"], reverse=True)

        for need in needs:
            if not excess:
                break

            amount_needed = need["amount"]
            for donor in excess:
                if donor["amount"] <= 0:
                    continue

                transfer = min(amount_needed, donor["amount"] * 0.7)  # Donor keeps some buffer

                self.agent_budgets[donor["name"]] -= transfer
                self.agent_budgets[need["name"]] += transfer
                donor["amount"] -= transfer
                amount_needed -= transfer

                logger.info(
                    f"PHASE 128: ARBITRAGE: {transfer:.1f} tokens from '{donor['name']}' -> '{need['name']}' (Priority: {need['priority']:.1f})"
                )

                if amount_needed <= 0:
                    break


def get_arbitrage_engine() -> ResourceArbitrageEngine:
    return ResourceArbitrageEngine()
