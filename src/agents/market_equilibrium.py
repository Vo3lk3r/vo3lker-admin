"""
Phase 94: Autonomous Resource Trading & Dynamic Market Equilibrium.
Analyzes market supply/demand to adjust suggested prices and maintain ecosystem stability.
"""

from datetime import datetime
from typing import Any

import structlog

from src.agents.market_models import ResourceType
from src.config import settings
from src.memory.manager import get_memory_manager
from src.shared_state import get_shared_state_manager

logger = structlog.get_logger(__name__)


class MarketEquilibriumEngine:
    """
    Analyzes Federated Market data to calculate Equilibrium Prices and Supply/Demand balance.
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
        self.repo_name = settings.repo_root.name
        self.memory = get_memory_manager()
        self.state = get_shared_state_manager()
        self._initialized = True
        self._cache = {}
        self._last_analysis = None
        logger.info(f"MarketEquilibriumEngine (Phase 94) initialized for {self.repo_name}.")

    async def run_analysis(self) -> dict[str, Any]:
        """Performs full market analysis across the mesh."""
        # 1. Fetch all market orders from mesh
        items = self.memory.search("market_order", limit=500)

        # Filter strictly for market_order type in metadata
        items = [i for i in items if i.metadata.get("type") == "market_order"]

        analysis = {"timestamp": datetime.now().isoformat(), "resources": {}, "global_index": 1.0}

        for res_type in ResourceType:
            res_val = res_type.value
            res_orders = [i for i in items if i.metadata.get("resource") == res_val]

            buys = [
                o for o in res_orders if o.metadata.get("order_type") == "buy" and o.metadata.get("status") == "open"
            ]
            sells = [
                o for o in res_orders if o.metadata.get("order_type") == "sell" and o.metadata.get("status") == "open"
            ]

            total_demand = sum(o.metadata.get("amount", 0) for o in buys)
            total_supply = sum(o.metadata.get("amount", 0) for o in sells)

            # Calculate Weighted Average Prices
            avg_buy_price = sum(o.metadata.get("price", 0) * o.metadata.get("amount", 0) for o in buys) / (
                total_demand or 1
            )
            avg_sell_price = sum(o.metadata.get("price", 0) * o.metadata.get("amount", 0) for o in sells) / (
                total_supply or 1
            )

            # Equilibrium Price (EP) - simple midpoint if both exist, otherwise last known
            if total_demand > 0 and total_supply > 0:
                equilibrium_price = (avg_buy_price + avg_sell_price) / 2
            elif total_demand > 0:
                equilibrium_price = avg_buy_price * 1.1  # Scarcity premium
            elif total_supply > 0:
                equilibrium_price = avg_sell_price * 0.9  # Surplus discount
            else:
                equilibrium_price = 1.0  # Default baseline

            supply_demand_ratio = total_supply / (total_demand or 1)

            analysis["resources"][res_val] = {
                "supply": total_supply,
                "demand": total_demand,
                "ratio": supply_demand_ratio,
                "equilibrium_price": round(equilibrium_price, 4),
                "volatility": 0.05 if supply_demand_ratio > 0.8 and supply_demand_ratio < 1.2 else 0.15,
                "status": "balanced"
                if 0.8 <= supply_demand_ratio <= 1.2
                else ("surplus" if supply_demand_ratio > 1.2 else "scarcity"),
            }

        # Calculate Global Equilibrium Index (GEI)
        ratios = [r["ratio"] for r in analysis["resources"].values()]
        analysis["global_index"] = round(sum(ratios) / (len(ratios) or 1), 2)

        # Save results to local state for dashboard
        await self.state.set("market:equilibrium", analysis, agent_name="MarketEquilibriumEngine")

        # Mesh update for cross-repo visibility
        self.memory.add(
            content=f"MARKET EQUILIBRIUM UPDATE: GEI={analysis['global_index']}",
            metadata={
                "type": "equilibrium_report",
                "global_index": analysis["global_index"],
                "timestamp": analysis["timestamp"],
            },
        )

        self._last_analysis = analysis
        logger.info(f"PHASE 94: Market Analysis Complete. GEI: {analysis['global_index']}")
        return analysis

    def get_suggested_price(self, resource: ResourceType) -> float:
        """Returns the suggested price for a resource based on the last analysis."""
        if not self._last_analysis:
            return 1.0
        res_data = self._last_analysis["resources"].get(resource.value)
        return res_data["equilibrium_price"] if res_data else 1.0


def get_equilibrium_engine() -> MarketEquilibriumEngine:
    return MarketEquilibriumEngine()
