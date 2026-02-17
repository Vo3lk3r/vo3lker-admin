"""
Auction Engine - Phase 93.
Facilitates federated auctions for swarm capabilities and resources.
"""

import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from src.agents.base import Agent, AgentConfig, AgentResult
from src.agents.economic_governance import EconomicEngine

logger = logging.getLogger("AuctionEngine")


@dataclass
class Bid:
    bid_id: str
    swarm_id: str
    amount: float
    timestamp: datetime
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class Auction:
    auction_id: str
    resource_type: str
    description: str
    start_time: datetime
    end_time: datetime
    min_bid: float
    status: str = "open"
    bids: list[Bid] = field(default_factory=list)
    winner_bid: Bid | None = None


class AuctionEngine(Agent):
    """
    Manages resource auctions between autonomous agent swarms.
    """

    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.auctions: dict[str, Auction] = {}
        self.economic_engine = EconomicEngine()

    async def run(self, state: dict[str, Any]) -> AgentResult:
        """
        Processes auction actions: create_auction, place_bid, close_auction.
        """
        action = state.get("action")

        if action == "create_auction":
            return await self._create_auction(state)
        elif action == "place_bid":
            return await self._place_bid(state)
        elif action == "close_auction":
            return await self._close_auction(state)

        return AgentResult(agent_name=self.config.name, status="error", output={"error": f"Unknown action: {action}"})

    async def _create_auction(self, state: dict[str, Any]) -> AgentResult:
        duration_min = self._coerce_int(state.get("duration_min", 5), default=5, minimum=1)
        min_bid = self._coerce_float(state.get("min_bid", 1.0), default=1.0, minimum=0.0)
        auction_id = str(uuid.uuid4())[:8]
        auction = Auction(
            auction_id=auction_id,
            resource_type=state.get("resource_type", "compute"),
            description=state.get("description", ""),
            start_time=datetime.now(),
            end_time=datetime.now() + timedelta(minutes=duration_min),
            min_bid=min_bid,
        )
        self.auctions[auction_id] = auction
        logger.info(f"Auction {auction_id} created for {auction.resource_type}")
        return AgentResult(agent_name=self.config.name, status="success", output={"auction_id": auction_id})

    # Public alias for master test suite compatibility
    async def create_auction(self, resource_type: str, description: str, min_bid: float, duration_min: int) -> str:
        state = {
            "action": "create_auction",
            "resource_type": resource_type,
            "description": description,
            "min_bid": min_bid,
            "duration_min": duration_min,
        }
        result = await self._create_auction(state)
        return result.output["auction_id"]

    async def _place_bid(self, state: dict[str, Any]) -> AgentResult:
        auction_id = state.get("auction_id")
        if auction_id not in self.auctions:
            return AgentResult(agent_name=self.config.name, status="error", output={"error": "Auction not found"})

        auction = self.auctions[auction_id]
        if auction.status != "open" or datetime.now() > auction.end_time:
            auction.status = "closed"
            return AgentResult(agent_name=self.config.name, status="error", output={"error": "Auction closed"})

        amount = self._coerce_float(state.get("amount", 0.0), default=0.0)
        if amount < auction.min_bid:
            return AgentResult(
                agent_name=self.config.name, status="error", output={"error": f"Bid below minimum {auction.min_bid}"}
            )

        bid = Bid(
            bid_id=str(uuid.uuid4())[:8],
            swarm_id=state.get("swarm_id", "unknown"),
            amount=amount,
            timestamp=datetime.now(),
            metadata=state.get("metadata", {}) if isinstance(state.get("metadata", {}), dict) else {},
        )
        auction.bids.append(bid)
        logger.info(f"Bid {bid.bid_id} placed on auction {auction_id} by {bid.swarm_id}")
        return AgentResult(agent_name=self.config.name, status="success", output={"bid_id": bid.bid_id})

    async def _close_auction(self, state: dict[str, Any]) -> AgentResult:
        auction_id = state.get("auction_id")
        if auction_id not in self.auctions:
            return AgentResult(agent_name=self.config.name, status="error", output={"error": "Auction not found"})

        auction = self.auctions[auction_id]
        auction.status = "closed"

        if not auction.bids:
            return AgentResult(agent_name=self.config.name, status="success", output={"winner": None})

        # Determine winner (highest bid)
        auction.winner_bid = max(auction.bids, key=lambda b: b.amount)

        # Settlement logic (simplified)
        logger.info(
            f"Auction {auction_id} closed. Winner: {auction.winner_bid.swarm_id} with {auction.winner_bid.amount}"
        )

        return AgentResult(
            agent_name=self.config.name,
            status="success",
            output={
                "winner": auction.winner_bid.swarm_id,
                "amount": auction.winner_bid.amount,
                "sla_id": f"SLA-{auction_id}-{auction.winner_bid.bid_id}",
            },
        )

    @staticmethod
    def _coerce_float(value: Any, default: float = 0.0, minimum: float | None = None) -> float:
        try:
            parsed = float(value)
        except (TypeError, ValueError):
            parsed = default
        if minimum is not None and parsed < minimum:
            return minimum
        return parsed

    @staticmethod
    def _coerce_int(value: Any, default: int = 0, minimum: int | None = None) -> int:
        try:
            parsed = int(value)
        except (TypeError, ValueError):
            parsed = default
        if minimum is not None and parsed < minimum:
            return minimum
        return parsed


def get_auction_engine() -> AuctionEngine:
    return AuctionEngine(AgentConfig(name="AuctionEngine", agent_type="auction"))
