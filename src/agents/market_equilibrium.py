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
        if not isinstance(items, list):
            items = []

        # Filter strictly for market_order type in metadata
        items = [i for i in items if self._metadata(i).get("type") == "market_order"]

        analysis = {"timestamp": datetime.now().isoformat(), "resources": {}, "global_index": 1.0}

        for res_type in ResourceType:
            res_val = res_type.value
            res_orders = [i for i in items if self._metadata(i).get("resource") == res_val]

            buys = [
                o
                for o in res_orders
                if self._metadata(o).get("order_type") == "buy" and self._metadata(o).get("status") == "open"
            ]
            sells = [
                o
                for o in res_orders
                if self._metadata(o).get("order_type") == "sell" and self._metadata(o).get("status") == "open"
            ]

            total_demand = sum(max(0.0, self._to_float(self._metadata(o).get("amount", 0))) for o in buys)
            total_supply = sum(max(0.0, self._to_float(self._metadata(o).get("amount", 0))) for o in sells)

            # Calculate Weighted Average Prices
            avg_buy_price = self._weighted_avg_price(buys, denominator=total_demand)
            avg_sell_price = self._weighted_avg_price(sells, denominator=total_supply)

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
        try:
            await self.state.set("market:equilibrium", analysis, agent_name="MarketEquilibriumEngine")
        except Exception as e:
            logger.warning("market_equilibrium_state_set_failed", error=str(e))

        # Mesh update for cross-repo visibility
        try:
            self.memory.add(
                content=f"MARKET EQUILIBRIUM UPDATE: GEI={analysis['global_index']}",
                metadata={
                    "type": "equilibrium_report",
                    "global_index": analysis["global_index"],
                    "timestamp": analysis["timestamp"],
                },
            )
        except Exception as e:
            logger.warning("market_equilibrium_memory_add_failed", error=str(e))

        self._last_analysis = analysis
        logger.info(f"PHASE 94: Market Analysis Complete. GEI: {analysis['global_index']}")
        return analysis

    def get_suggested_price(self, resource: ResourceType) -> float:
        """Returns the suggested price for a resource based on the last analysis."""
        if not self._last_analysis:
            return 1.0
        resources = self._last_analysis.get("resources", {})
        if not isinstance(resources, dict):
            return 1.0
        res_data = resources.get(resource.value)
        if not isinstance(res_data, dict):
            return 1.0
        return self._to_float(res_data.get("equilibrium_price"), default=1.0)

    @staticmethod
    def _metadata(item: Any) -> dict[str, Any]:
        metadata = getattr(item, "metadata", {})
        return metadata if isinstance(metadata, dict) else {}

    @staticmethod
    def _to_float(value: Any, default: float = 0.0) -> float:
        try:
            return float(value)
        except (TypeError, ValueError):
            return default

    def _weighted_avg_price(self, orders: list[Any], denominator: float) -> float:
        if denominator <= 0:
            return 0.0
        weighted_total = 0.0
        for order in orders:
            metadata = self._metadata(order)
            amount = max(0.0, self._to_float(metadata.get("amount", 0)))
            if amount <= 0:
                continue
            price = max(0.0, self._to_float(metadata.get("price", 0)))
            weighted_total += price * amount
        return weighted_total / denominator


def get_equilibrium_engine() -> MarketEquilibriumEngine:
    return MarketEquilibriumEngine()
