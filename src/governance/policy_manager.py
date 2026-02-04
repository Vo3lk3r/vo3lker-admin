"""
Phase 123: Federated Policy Enforcement.
Allows defining and enforcing governance policies across the swarm.
Policies can be global (SSOT) or local to specific agents/workflows.
"""

import json
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any

from src.logging_config import get_logger
from src.shared_state import SharedStateManager

logger = get_logger(__name__)


class PolicyEffect(Enum):
    ALLOW = "allow"
    DENY = "deny"
    WARN = "warn"


@dataclass
class Policy:
    id: str
    description: str
    effect: PolicyEffect
    condition: str  # Simple condition string or logic
    scope: str = "global"  # global, agent_type, or agent_id
    metadata: dict[str, Any] = field(default_factory=dict)


class FederatedPolicyManager:
    """
    Singleton manager for federated policies.
    Policies are stored in the shared state for cross-project visibility.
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
        self.state_manager = SharedStateManager()
        self.local_policies_path = Path("config/policies.json")
        self._policies: dict[str, Policy] = {}
        self._initialized = True
        logger.info("PHASE 123: FederatedPolicyManager initialized.")

    async def load_policies(self):
        """Loads policies from local config and shared state."""
        # 1. Load from local file
        if self.local_policies_path.exists():
            try:
                with open(self.local_policies_path) as f:
                    data = json.load(f)
                    for p_data in data.get("policies", []):
                        p = Policy(
                            id=p_data["id"],
                            description=p_data["description"],
                            effect=PolicyEffect(p_data["effect"]),
                            condition=p_data["condition"],
                            scope=p_data.get("scope", "global"),
                            metadata=p_data.get("metadata", {}),
                        )
                        self._policies[p.id] = p
                logger.info(f"PHASE 123: Loaded {len(self._policies)} local policies.")
            except Exception as e:
                logger.error(f"PHASE 123: Failed to load local policies: {e}")

        # 2. Sync with shared state (Federated part)
        # In a real scenario, we'd fetch from a global key
        global_policies = self.state_manager.get("global:policies")
        if global_policies and isinstance(global_policies, list):
            for p_data in global_policies:
                if p_data["id"] not in self._policies:
                    p = Policy(
                        id=p_data["id"],
                        description=p_data["description"],
                        effect=PolicyEffect(p_data["effect"]),
                        condition=p_data["condition"],
                        scope=p_data.get("scope", "global"),
                        metadata=p_data.get("metadata", {}),
                    )
                    self._policies[p.id] = p
            logger.info("PHASE 123: Synchronized with federated global policies.")

        # 3. Sync with L2 Mesh policies (Phase 101/123 Integration)
        try:
            from src.sovereignty_engine import get_sovereignty_engine

            sov_engine = get_sovereignty_engine()
            l2_policies = sov_engine.mesh.policies
            if l2_policies:
                for swarm_id, p_data in l2_policies.items():
                    policy_id = f"l2_{swarm_id}_governance"
                    if policy_id not in self._policies:
                        # Map L2 actions to federated policies
                        allowed = p_data.get("allowed_actions", [])
                        effect = PolicyEffect.ALLOW if "agent_execution" in allowed else PolicyEffect.DENY

                        p = Policy(
                            id=policy_id,
                            description=f"L2 Sovereign Policy for {swarm_id}",
                            effect=effect,
                            condition="agent_execution",
                            scope=swarm_id,
                            metadata=p_data,
                        )
                        self._policies[p.id] = p
                logger.info(f"PHASE 123: Synchronized with {len(l2_policies)} L2 Mesh policies.")
        except Exception as e:
            logger.error(f"PHASE 123: Failed to sync with L2 Mesh: {e}")

    async def check_compliance(self, action: str, agent_name: str, data: dict) -> tuple[bool, str]:
        """
        Checks if an action by an agent is compliant with active policies.
        Returns (is_compliant, reason).
        """
        if not self._policies:
            await self.load_policies()

        for policy in self._policies.values():
            # Filter by scope
            if policy.scope != "global" and policy.scope != agent_name:
                continue

            # Simple condition matching (extendable)
            # Check action, keys, and values
            match_found = policy.condition in action or any(
                policy.condition in str(k) or policy.condition in str(v) for k, v in data.items()
            )

            if match_found:
                if policy.effect == PolicyEffect.DENY:
                    logger.warning(f"PHASE 123: Policy Violation! Policy: {policy.id}, Agent: {agent_name}")
                    return False, f"Policy Violation: {policy.description}"
                elif policy.effect == PolicyEffect.WARN:
                    logger.info(f"PHASE 123: Policy Warning. Policy: {policy.id}, Agent: {agent_name}")

        return True, ""

    def add_policy(self, policy: Policy):
        """Adds a new policy locally."""
        self._policies[policy.id] = policy
        logger.info(f"PHASE 123: Added local policy: {policy.id}")


def get_policy_manager() -> FederatedPolicyManager:
    return FederatedPolicyManager()


def reset_policy_manager_singleton() -> None:
    """Reset the global policy manager singleton (for testing)."""
    FederatedPolicyManager._instance = None
