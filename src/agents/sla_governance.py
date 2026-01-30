import uuid
from datetime import datetime, timedelta

import structlog

from src.agents.economic_governance import get_economic_engine
from src.agents.sla_models import AgreementStatus, ServiceAgreement
from src.config import settings
from src.memory.manager import get_memory_manager
from src.shared_state import get_shared_state_manager

logger = structlog.get_logger(__name__)


class SLAGovernanceEngine:
    """
    Phase 95: Autonomous SLA & Dispute Governance.
    Tracks Swarm-to-Swarm Service Agreements (SSA) and enforces compliance.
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
        self._initialized = True
        logger.info(f"SLAGovernanceEngine (Phase 95) initialized for {self.repo_name}.")

    async def create_agreement(
        self,
        provider_swarm: str,
        consumer_swarm: str,
        service_type: str,
        service_id: str,
        price: float,
        metrics: dict,
        duration_minutes: int = 60,
    ) -> str:
        """Creates a new Service Level Agreement."""
        agreement_id = f"ssa_{str(uuid.uuid4())[:8]}"
        deadline = (datetime.now() + timedelta(minutes=duration_minutes)).isoformat()

        agreement = ServiceAgreement(
            id=agreement_id,
            provider_swarm=provider_swarm,
            consumer_swarm=consumer_swarm,
            service_type=service_type,
            service_id=service_id,
            price=price,
            deadline=deadline,
            metrics_target=metrics,
        )

        # 1. Store in local state
        await self.state.set(
            f"sla:agreement:{agreement_id}", self._serialize_agreement(agreement), agent_name="SLAGovernanceEngine"
        )

        # 2. Publish to Mesh
        self.memory.add(
            content=f"SSA CREATED: {agreement_id} between {provider_swarm} and {consumer_swarm} for {service_type}",
            metadata={
                "type": "ssa_event",
                "event": "created",
                "agreement_id": agreement_id,
                "provider": provider_swarm,
                "consumer": consumer_swarm,
                "price": price,
                "deadline": deadline,
            },
        )

        logger.info(f"Phase 95: Agreement {agreement_id} created.")
        return agreement_id

    async def report_performance(self, agreement_id: str, actual_metrics: dict):
        """Reports performance for an agreement and checks for breaches."""
        agreement_data = self.state.get(f"sla:agreement:{agreement_id}")
        if not agreement_data:
            logger.warning(f"Agreement {agreement_id} not found.")
            return

        agreement = self._deserialize_agreement(agreement_data)

        # PHASE 95+: Track performance history
        actual_metrics["timestamp"] = datetime.now().isoformat()
        agreement.performance_history.append(actual_metrics)

        # Simple compliance check
        breaches = []

        # P95 Latency Calculation if requested
        if "latency_p95_max" in agreement.metrics_target:
            latencies = [m.get("latency") for m in agreement.performance_history if "latency" in m]
            if latencies:
                latencies.sort()
                p95_idx = int(len(latencies) * 0.95)
                p95_latency = latencies[p95_idx]
                target = agreement.metrics_target["latency_p95_max"]
                if p95_latency > target:
                    breaches.append(f"latency_p95 exceeded: {p95_latency:.3f} > {target}")

        for metric, target in agreement.metrics_target.items():
            if metric == "latency_p95_max":
                continue  # Handled above

            actual = actual_metrics.get(metric)
            if actual is None:
                continue

            # Assuming 'max' metrics (like latency)
            if "max" in metric and actual > target:
                breaches.append(f"{metric} exceeded: {actual} > {target}")
            # Assuming 'min' metrics (like success_rate)
            elif "min" in metric and actual < target:
                breaches.append(f"{metric} below target: {actual} < {target}")

        if breaches:
            await self._trigger_dispute(agreement, breaches)
        else:
            # Update state with history even if no breach
            await self.state.set(
                f"sla:agreement:{agreement_id}", self._serialize_agreement(agreement), agent_name="SLAGovernanceEngine"
            )
            logger.info(f"Agreement {agreement_id} performance check passed.")

    async def _trigger_dispute(self, agreement: ServiceAgreement, breaches: list[str]):
        """Triggers a dispute and potentially slashes the provider's budget."""
        agreement.status = AgreementStatus.BREACHED
        penalty_amount = agreement.price * 0.5  # 50% penalty for breach

        logger.error(
            f"SLA BREACH in {agreement.id}: {breaches}. Slashing {agreement.provider_swarm} by {penalty_amount}"
        )

        # 1. Update State
        await self.state.set(
            f"sla:agreement:{agreement.id}", self._serialize_agreement(agreement), agent_name="SLAGovernanceEngine"
        )

        # 2. Economic Slashing (integration with EconomicEngine)
        # In a real system, this would move funds back to the consumer
        await self.economic.record_transaction(swarm_id=agreement.provider_swarm, cost=penalty_amount)

        # 3. Log to Mesh
        self.memory.add(
            content=f"SLA BREACH: {agreement.id} by {agreement.provider_swarm}. Penalty: {penalty_amount}",
            metadata={
                "type": "ssa_event",
                "event": "breach",
                "agreement_id": agreement.id,
                "provider": agreement.provider_swarm,
                "penalty": penalty_amount,
                "breaches": "|".join(breaches),
            },
        )

    def _serialize_agreement(self, agreement: ServiceAgreement) -> dict:
        return {
            "id": agreement.id,
            "provider_swarm": agreement.provider_swarm,
            "consumer_swarm": agreement.consumer_swarm,
            "service_type": agreement.service_type,
            "service_id": agreement.service_id,
            "price": agreement.price,
            "deadline": agreement.deadline,
            "metrics_target": agreement.metrics_target,
            "status": agreement.status.value,
            "created_at": agreement.created_at,
            "compliance_score": agreement.compliance_score,
            "performance_history": agreement.performance_history,
        }

    def _deserialize_agreement(self, data: dict) -> ServiceAgreement:
        return ServiceAgreement(
            id=data["id"],
            provider_swarm=data["provider_swarm"],
            consumer_swarm=data["consumer_swarm"],
            service_type=data["service_type"],
            service_id=data["service_id"],
            price=data["price"],
            deadline=data["deadline"],
            metrics_target=data["metrics_target"],
            status=AgreementStatus(data["status"]),
            created_at=data["created_at"],
            compliance_score=data.get("compliance_score", 1.0),
            performance_history=data.get("performance_history", []),
        )


def get_sla_engine():
    return SLAGovernanceEngine()
