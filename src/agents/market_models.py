from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class OrderType(Enum):
    BUY = "buy"
    SELL = "sell"


class ResourceType(Enum):
    CPU = "cpu"
    MEMORY = "memory"
    TOKENS = "tokens"


@dataclass
class MarketOrder:
    id: str
    swarm_id: str
    repo: str
    type: OrderType
    resource: ResourceType
    amount: float
    price_per_unit: float
    status: str = "open"  # open, filled, cancelled
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
