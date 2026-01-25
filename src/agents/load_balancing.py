"""
Phase 75: Swarm-based Dynamic Load Balancing.
Redistributes tasks among neural swarms to optimize throughput and resource utilization.
"""

from dataclasses import dataclass, field
from datetime import datetime

import structlog

from src.shared_state import get_shared_state_manager

logger = structlog.get_logger(__name__)


@dataclass
class SwarmHealth:
    swarm_id: str
    load_factor: float  # 0.0 to 1.0
    queue_depth: int
    is_healthy: bool
    last_check: str = field(default_factory=lambda: datetime.now().isoformat())


class LoadBalancingEngine:
    """
    Engine for dynamic load balancing across swarms.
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
        self.swarm_health: dict[str, SwarmHealth] = {}
        self._initialized = True
        logger.info("LoadBalancingEngine (Phase 75) initialized.")

    async def report_health(self, swarm_id: str, load: float, queue: int):
        """Report health and load metrics for a swarm."""
        health = SwarmHealth(
            swarm_id=swarm_id, load_factor=load, queue_depth=queue, is_healthy=load < 0.9 and queue < 10
        )
        self.swarm_health[swarm_id] = health

        await self.state_manager.set(
            f"swarms:health:{swarm_id}",
            {"load": health.load_factor, "queue": health.queue_depth, "healthy": health.is_healthy},
        )

        if not health.is_healthy:
            logger.warning(f"PHASE 75: Swarm '{swarm_id}' is OVERLOADED (Load: {load:.2f}, Queue: {queue})")

    async def balance_load(self, task_domain: str) -> str:
        """Find the best swarm to handle a task for a given domain."""
        # Simple balancing: Choose the least loaded healthy swarm in the domain,
        # or fall back to any healthy swarm if domain-specific is overloaded.

        # In this simulation, we'll just look at all registered swarms.
        available_swarms = [h for h in self.swarm_health.values() if h.is_healthy]

        if not available_swarms:
            logger.error("PHASE 75: NO HEALTHY SWARMS AVAILABLE! Falling back to default.")
            return task_domain

        # Sort by load factor (ascending)
        best_swarm = min(available_swarms, key=lambda x: x.load_factor)

        if best_swarm.swarm_id != task_domain:
            logger.info(
                f"PHASE 75: Re-routing task from '{task_domain}' to '{best_swarm.swarm_id}' for load balancing."
            )
            return best_swarm.swarm_id

        return task_domain


def get_load_balancing_engine() -> LoadBalancingEngine:
    return LoadBalancingEngine()
