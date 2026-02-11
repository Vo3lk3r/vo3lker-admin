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

    def __post_init__(self):
        self.id = str(self.id or "").strip()
        self.provider_swarm = str(self.provider_swarm or "").strip()
        self.consumer_swarm = str(self.consumer_swarm or "").strip()
        self.service_type = str(self.service_type or "").strip()
        self.service_id = str(self.service_id or "").strip()
        self.deadline = str(self.deadline or "").strip()
        if not self.id:
            raise ValueError("id is required")
        if not self.provider_swarm or not self.consumer_swarm:
            raise ValueError("provider_swarm and consumer_swarm are required")
        if not self.service_type or not self.service_id:
            raise ValueError("service_type and service_id are required")
        if not self.deadline:
            raise ValueError("deadline is required")

        try:
            self.price = float(self.price)
        except Exception:
            self.price = 0.0
        if self.price < 0:
            self.price = 0.0

        if not isinstance(self.status, AgreementStatus):
            try:
                self.status = AgreementStatus(str(self.status).lower())
            except Exception:
                self.status = AgreementStatus.ACTIVE

        if not isinstance(self.metrics_target, dict):
            self.metrics_target = {}

        try:
            self.compliance_score = float(self.compliance_score)
        except Exception:
            self.compliance_score = 1.0
        self.compliance_score = max(0.0, min(1.0, self.compliance_score))

        if self.completed_at is not None:
            self.completed_at = str(self.completed_at)
        if not isinstance(self.performance_history, list):
            self.performance_history = []
