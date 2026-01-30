"""
Sovereignty Agent - Manager of autonomous swarm decisions for Phase 100.
"""

from typing import Any

from src.agents.base import Agent, AgentConfig
from src.logging_config import get_logger
from src.sovereignty_engine import get_sovereignty_engine

logger = get_logger(__name__)


class SovereigntyAgent(Agent):
    """Agent responsible for autonomous swarm governance and policy management."""

    def __init__(self, config: AgentConfig | None = None):
        super().__init__(
            config
            or AgentConfig(
                name="SovereigntyAgent",
                agent_type="SOVEREIGNTY_GOVERNOR",
                goal="Ensure swarm autonomy and enforce sovereign policies across the ecosystem.",
            )
        )
        self.engine = get_sovereignty_engine()

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """
        Manages sovereignty tasks: policy updates, action validation, and autonomy enforcement.

        Input expected:
        {
            "action": "validate_action" | "update_policy" | "check_autonomy",
            "swarm_id": "swarm_123",
            "details": { ... }
        }
        """
        action = input_data.get("action", "check_autonomy")
        swarm_id = input_data.get("swarm_id", "default_swarm")
        details = input_data.get("details", {})

        if action == "validate_action":
            target_action = details.get("target_action")
            is_valid = await self.engine.validate_action(swarm_id, target_action, details)
            return {
                "decision": "allowed" if is_valid else "blocked",
                "swarm_id": swarm_id,
                "action": target_action,
                "reason": "Sovereign policy check complete via L2 Mesh.",
            }

        elif action == "update_policy":
            new_policy = details.get("new_policy")
            success = await self.engine.update_swarm_policy(swarm_id, new_policy)
            return {
                "status": "success" if success else "failed",
                "swarm_id": swarm_id,
                "action": "policy_update_l2",
                "new_policy": new_policy if success else None,
                "l2_verifiable": True,
            }

        elif action == "verify_governance":
            verification = await self.engine.verify_governance(swarm_id)
            return {
                "status": "verified" if verification["l2_synced"] else "error",
                "swarm_id": swarm_id,
                "l2_details": verification,
            }

        elif action == "anchor_state":
            states = details.get("states", {})
            receipt = await self.engine.anchor_global_state(states)
            return {"status": "success", "receipt": receipt, "l2_block": receipt["latest_block"]}

        else:  # check_autonomy
            policy = await self.engine.get_swarm_policy(swarm_id)
            return {
                "status": "autonomous",
                "swarm_id": swarm_id,
                "l2_backed": True,
                "policy_summary": {
                    "mode": policy.get("governance_mode"),
                    "allowed_actions_count": len(policy.get("allowed_actions", [])),
                },
            }
