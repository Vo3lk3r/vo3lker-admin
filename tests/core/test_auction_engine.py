from __future__ import annotations

from datetime import datetime

import pytest

from src.agents.auction_engine import AuctionEngine
from src.agents.base import AgentConfig


def _engine() -> AuctionEngine:
    return AuctionEngine(AgentConfig(name="AuctionEngine", agent_type="auction"))


@pytest.mark.asyncio
async def test_create_auction_coerces_invalid_duration_and_min_bid():
    engine = _engine()
    res = await engine._create_auction(
        {
            "duration_min": "not-int",
            "min_bid": "oops",
            "resource_type": "gpu",
        }
    )

    assert res.status == "success"
    auction_id = res.output["auction_id"]
    auction = engine.auctions[auction_id]
    assert auction.min_bid == 1.0
    assert auction.end_time > datetime.now()


@pytest.mark.asyncio
async def test_place_bid_handles_non_numeric_amount_and_metadata_shape():
    engine = _engine()
    created = await engine._create_auction({"min_bid": 2.0, "duration_min": 5})
    auction_id = created.output["auction_id"]

    bad_bid = await engine._place_bid({"auction_id": auction_id, "amount": "nan?"})
    assert bad_bid.status == "error"
    assert "Bid below minimum" in bad_bid.output["error"]

    ok_bid = await engine._place_bid(
        {
            "auction_id": auction_id,
            "amount": "2.5",
            "metadata": ["not-a-dict"],
            "swarm_id": "swarm-a",
        }
    )
    assert ok_bid.status == "success"
    assert engine.auctions[auction_id].bids[0].metadata == {}
    assert engine.auctions[auction_id].bids[0].amount == 2.5


@pytest.mark.asyncio
async def test_run_unknown_action_returns_error():
    engine = _engine()
    res = await engine.run({"action": "unknown_action"})
    assert res.status == "error"
    assert "Unknown action" in res.output["error"]
