from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class AgreementStatus(Enum):
    ACTIVE = "active"
    COMPLETED = "completed"
    BREACHED = "breached"
    DISPUTED = "disputed"
    SETTLED = "settled"


@dataclass
class ServiceAgreement:
    id: str
    provider_swarm: str
    consumer_swarm: str
    service_type: str  # capability or resource
    service_id: str  # auction_id or order_id
    price: float
    deadline: str
    metrics_target: dict  # e.g., {"latency_max": 0.5, "success_rate_min": 0.95}
    status: AgreementStatus = AgreementStatus.ACTIVE
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    completed_at: str | None = None
    compliance_score: float = 1.0
    performance_history: list[dict] = field(default_factory=list)
