"""
Phase 91: Autonomous Resource Trading & Dynamic Market Equilibrium.
Enables swarms to trade compute resources (CPU, Memory, Tokens) across federated repositories.
"""

import asyncio
import uuid
from datetime import datetime
from typing import Any

import structlog

from src.agents.economic_governance import get_economic_engine
from src.agents.market_equilibrium import get_equilibrium_engine
from src.agents.market_models import MarketOrder, OrderType, ResourceType
from src.agents.sla_governance import get_sla_engine
from src.config import settings
from src.memory.manager import get_memory_manager
from src.shared_state import get_shared_state_manager

logger = structlog.get_logger(__name__)


class MarketEngine:
    """
    Autonomous Resource Marketplace for Federated Swarms.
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
        self.economic = get_economic_engine()
        self.equilibrium = get_equilibrium_engine()
        self.sla = get_sla_engine()
        self._initialized = True
        logger.info(f"MarketEngine (Phase 91) initialized for {self.repo_name}.")

    async def post_order(
        self, swarm_id: str, order_type: OrderType, resource: ResourceType, amount: float, price: float
    ) -> str:
        """Posts a buy or sell order to the marketplace."""
        order_id = str(uuid.uuid4())[:8]
        order = MarketOrder(
            id=order_id,
            swarm_id=swarm_id,
            repo=self.repo_name,
            type=order_type,
            resource=resource,
            amount=amount,
            price_per_unit=price,
        )

        # 1. Local Persistence
        await self.state.set(f"market:order:{order_id}", self._serialize_order(order))

        # 2. Publish to Federated Mesh
        self.memory.add(
            content=f"MARKET ORDER: {order_type.value.upper()} {amount} {resource.value} @ {price} by {swarm_id} ({self.repo_name})",
            metadata={
                "type": "market_order",
                "order_id": order_id,
                "swarm_id": swarm_id,
                "repo": self.repo_name,
                "order_type": order_type.value,
                "resource": resource.value,
                "amount": amount,
                "price": price,
                "status": "open",
            },
        )

        logger.info(
            f"PHASE 91: Order '{order_id}' ({order_type.value}) posted by {swarm_id}: {amount} {resource.value} @ {price}"
        )

        # 3. Trigger immediate matching check
        await self.match_orders()

        return order_id

    async def match_orders(self):
        """Attempts to match open buy and sell orders across the ecosystem."""
        # Retrieve all orders and filter manually
        all_items = self.memory.search("", limit=100)
        logger.info(f"PHASE 91: Found {len(all_items)} potential market items in mesh.")

        # Deduplicate and get latest status for each order_id
        latest_orders = {}
        for item in all_items:
            if item.metadata.get("type") == "market_order":
                oid = item.metadata.get("order_id")
                if oid not in latest_orders:
                    latest_orders[oid] = item
                else:
                    # If we find a 'filled' status for an ID, it's definitely filled
                    if item.metadata.get("status") == "filled" or item.metadata.get("updated_at", "") > latest_orders[
                        oid
                    ].metadata.get("updated_at", ""):
                        latest_orders[oid] = item

        open_orders = [o for o in latest_orders.values() if o.metadata.get("status") == "open"]
        logger.info(f"PHASE 91: Found {len(open_orders)} deduplicated OPEN market orders.")
        for o in open_orders:
            logger.info(
                f"PHASE 91: Open Order: {o.metadata.get('order_id')} type={o.metadata.get('order_type')} resource={o.metadata.get('resource')}"
            )

        buys = [o for o in open_orders if o.metadata.get("order_type") == "buy"]
        sells = [o for o in open_orders if o.metadata.get("order_type") == "sell"]

        for buy in buys:
            for sell in sells:
                logger.info(
                    f"PHASE 91: Checking pair: Buy {buy.metadata['amount']} {buy.metadata['resource']} @ {buy.metadata['price']} vs Sell {sell.metadata['amount']} {sell.metadata['resource']} @ {sell.metadata['price']}"
                )
                if buy.metadata["resource"] == sell.metadata["resource"] and float(buy.metadata["price"]) >= float(
                    sell.metadata["price"]
                ):
                    # Match Found!
                    match_amount = min(buy.metadata["amount"], sell.metadata["amount"])
                    match_price = sell.metadata["price"]  # Seller's price

                    await self._execute_trade(buy, sell, match_amount, match_price)

                    # PHASE 94: Trigger Equilibrium Analysis
                    asyncio.create_task(self.equilibrium.run_analysis())

                    return  # Exit after one match to avoid race conditions in this iteration

    async def _execute_trade(self, buy: Any, sell: Any, amount: float, price: float):
        """Executes a trade between two swarms."""
        buy_id = buy.metadata["order_id"]
        sell_id = sell.metadata["order_id"]

        # Double-check local status to prevent race conditions
        buy_status = self.state.get(f"market:order:{buy_id}:status")
        sell_status = self.state.get(f"market:order:{sell_id}:status")

        if buy_status == "filled" or sell_status == "filled":
            logger.info("PHASE 91: Trade skipped - one of the orders is already filled.")
            return

        total_cost = amount * price

        buyer_repo = buy.metadata["repo"]
        sell.metadata["repo"]
        buyer_swarm = buy.metadata["swarm_id"]
        seller_swarm = sell.metadata["swarm_id"]
        resource = buy.metadata["resource"]

        logger.info(
            f"PHASE 91: Executing trade: {buyer_swarm} buys {amount} {resource} from {seller_swarm} for {total_cost:.4f} USD"
        )

        # 1. Economic Settlement (Mocked for local repo, would be federated in full implementation)
        # In a real scenario, this would use the EconomicEngine's cross-repo sharding
        if buyer_repo == self.repo_name:
            authorized = await self.economic.is_authorized(buyer_swarm, total_cost)
            if not authorized:
                logger.warning(f"PHASE 91: Trade failed - {buyer_swarm} has insufficient budget.")
                return
            await self.economic.record_transaction(buyer_swarm, total_cost)

        # 2. Create SLA (Phase 95)
        await self.sla.create_agreement(
            provider_swarm=seller_swarm,
            consumer_swarm=buyer_swarm,
            service_type="resource",
            service_id=buy_id,
            price=total_cost,
            metrics={"delivery_time_max": 5.0, "quality_min": 0.8},  # Default resource targets
        )
        # (Simplified: Mark both as filled if amounts match exactly)
        logger.info(f"DEBUG: Storing TRADE EXECUTED in memory manager ID {id(self.memory)}")
        self.memory.add(
            content=f"TRADE EXECUTED: {buyer_swarm} bought {amount} {resource} from {seller_swarm}",
            metadata={
                "type": "trade_execution",
                "buyer": buyer_swarm,
                "seller": seller_swarm,
                "amount": amount,
                "price": price,
                "resource": resource,
                "timestamp": datetime.now().isoformat(),
            },
        )

        # Update original orders (simplified local state update and mesh update)
        await self.state.set(f"market:order:{buy.metadata['order_id']}:status", "filled")
        await self.state.set(f"market:order:{sell.metadata['order_id']}:status", "filled")

        # Publish 'filled' status to mesh to prevent double-matching
        for item in [buy, sell]:
            self.memory.add(
                content=f"MARKET ORDER UPDATED: {item.metadata['order_id']} STATUS: filled",
                metadata={**item.metadata, "status": "filled", "updated_at": datetime.now().isoformat()},
            )

    def _serialize_order(self, order: MarketOrder) -> dict:
        return {
            "id": order.id,
            "swarm_id": order.swarm_id,
            "repo": order.repo,
            "type": order.type.value,
            "resource": order.resource.value,
            "amount": order.amount,
            "price": order.price_per_unit,
            "status": order.status,
            "created_at": order.created_at,
        }


def get_market_engine() -> MarketEngine:
    return MarketEngine()


def reset_market_engine_singleton():
    """Resets the MarketEngine singleton instance."""
    MarketEngine._instance = None
