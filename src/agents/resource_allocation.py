"""
Phase 73: Swarm-based Autonomous Resource Allocation.
Manages compute resources and API budgets across multiple neural swarms.
"""

from dataclasses import dataclass, field
from datetime import datetime

import structlog

from src.shared_state import get_shared_state_manager

logger = structlog.get_logger(__name__)


@dataclass
class ResourceQuota:
    cpu_limit: float  # 0.0 to 1.0 (percentage of available)
    memory_limit_mb: int
    api_budget_tokens: int
    priority: int  # 1 (low) to 10 (critical)


@dataclass
class ResourceUsage:
    cpu_usage: float
    memory_usage_mb: int
    tokens_consumed: int
    last_update: str = field(default_factory=lambda: datetime.now().isoformat())


class ResourceAllocationEngine:
    """
    Engine for autonomous resource allocation across swarms.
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
        self.state_manager = get_shared_state_manager()
        self.quotas: dict[str, ResourceQuota] = {}
        self.usage: dict[str, ResourceUsage] = {}
        self._initialized = True
        logger.info("ResourceAllocationEngine (Phase 73) initialized.")

    async def allocate_resources(self, swarm_id: str, priority: int = 5) -> ResourceQuota:
        """Allocate resources for a new or existing swarm based on priority."""
        # Default allocation logic
        cpu = 0.2 + (priority * 0.05)
        mem = 256 + (priority * 128)
        tokens = 10000 + (priority * 5000)

        quota = ResourceQuota(cpu_limit=min(1.0, cpu), memory_limit_mb=mem, api_budget_tokens=tokens, priority=priority)

        self.quotas[swarm_id] = quota
        if swarm_id not in self.usage:
            self.usage[swarm_id] = ResourceUsage(0.0, 0, 0)

        await self.state_manager.set(
            f"resources:quota:{swarm_id}",
            {
                "cpu": quota.cpu_limit,
                "memory": quota.memory_limit_mb,
                "tokens": quota.api_budget_tokens,
                "priority": quota.priority,
            },
        )

        logger.info(f"PHASE 73: Allocated resources for swarm '{swarm_id}' (Priority {priority})")
        return quota

    async def report_usage(self, swarm_id: str, cpu: float, mem: int, tokens: int):
        """Report resource usage and check against quotas."""
        if swarm_id not in self.quotas:
            await self.allocate_resources(swarm_id)

        usage = ResourceUsage(cpu, mem, tokens)
        self.usage[swarm_id] = usage
        quota = self.quotas[swarm_id]

        violations = []
        if cpu > quota.cpu_limit:
            violations.append("cpu_limit_exceeded")
        if mem > quota.memory_limit_mb:
            violations.append("memory_limit_exceeded")
        if tokens > quota.api_budget_tokens:
            violations.append("token_budget_exceeded")

        if violations:
            logger.warning(f"PHASE 73: Resource violations detected for swarm '{swarm_id}': {violations}")
            # Trigger autonomous remediation (Phase 73 logic)
            await self._remediate_violations(swarm_id, violations)

        await self.state_manager.set(
            f"resources:usage:{swarm_id}", {"cpu": cpu, "memory": mem, "tokens": tokens, "violations": violations}
        )

    async def _remediate_violations(self, swarm_id: str, violations: list[str]):
        """Autonomous remediation logic: Throttling or budget expansion."""
        quota = self.quotas[swarm_id]
        if "token_budget_exceeded" in violations and quota.priority > 7:
            # High priority swarms get automatic budget expansion
            new_tokens = int(quota.api_budget_tokens * 1.5)
            quota.api_budget_tokens = new_tokens
            logger.info(f"PHASE 73: High priority remediation - Expanded token budget for '{swarm_id}' to {new_tokens}")
        elif "cpu_limit_exceeded" in violations:
            # Throttling simulation
            logger.info(f"PHASE 73: Remediation - Throttling swarm '{swarm_id}' to enforce CPU limits.")

        self.quotas[swarm_id] = quota


def get_resource_allocation_engine() -> ResourceAllocationEngine:
    return ResourceAllocationEngine()
