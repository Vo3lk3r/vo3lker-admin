import json
from typing import Any

from src.config import settings
from src.logging_config import get_logger

logger = get_logger(__name__)


class SharedPolicyManager:
    """
    Manages governance policies shared across federated repositories.
    """

    def __init__(self):
        self.local_policy_path = settings.repo_root / "governance_policy.json"
        self.federated_policies: dict[str, dict[str, Any]] = {}

    def load_policies(self) -> None:
        """
        Load policies from local and federated repositories.
        """
        # Load local
        if self.local_policy_path.exists():
            try:
                with open(self.local_policy_path, encoding="utf-8") as f:
                    self.federated_policies["local"] = json.load(f)
            except Exception as e:
                logger.error(f"Failed to load local policy: {e}")

        # Load federated
        for repo_path in settings.federated_repos:
            policy_path = repo_path / "governance_policy.json"
            if policy_path.exists():
                try:
                    with open(policy_path, encoding="utf-8") as f:
                        repo_name = repo_path.name
                        self.federated_policies[repo_name] = json.load(f)
                        logger.info(f"Loaded shared policy from {repo_name}")
                except Exception as e:
                    logger.warning(f"Failed to load shared policy from {repo_path}: {e}")

    def get_aggregated_policy(self) -> dict[str, Any]:
        """
        Merge all policies into a single active governance set.
        In case of conflict, stricter limits or local overrides apply.
        """
        aggregated = self.federated_policies.get("local", {}).copy()

        for repo, policy in self.federated_policies.items():
            if repo == "local":
                continue

            # Merge logic (example: take the minimum of cost limits)
            if "cost_limits" in policy:
                agg_costs = aggregated.get("cost_limits", {})
                for key, val in policy["cost_limits"].items():
                    if key in agg_costs:
                        agg_costs[key] = min(agg_costs[key], val)
                    else:
                        agg_costs[key] = val
                aggregated["cost_limits"] = agg_costs

            # Add other merge categories (compliance, security, etc.)
            if "security_scopes" in policy:
                agg_scopes = aggregated.get("security_scopes", [])
                agg_scopes.extend([s for s in policy["security_scopes"] if s not in agg_scopes])
                aggregated["security_scopes"] = agg_scopes

        return aggregated

    def check_compliance(self, action: str, params: dict[str, Any]) -> tuple[bool, str]:
        """
        Check if an action complies with the aggregated federated policy.
        """
        policy = self.get_aggregated_policy()

        # Example check for cost
        if action == "token_usage" and "cost_limits" in policy:
            tokens = params.get("tokens", 0)
            limit = policy["cost_limits"].get("max_tokens_per_run", 10000)
            if tokens > limit:
                return False, f"Token usage {tokens} exceeds shared policy limit {limit}"

        # Example check for security
        if action == "access_repo" and "security_scopes" in policy:
            target_repo = params.get("repo")
            if target_repo not in policy["security_scopes"]:
                return False, f"Access to repo {target_repo} not allowed by shared policy"

        return True, "Compliant"

    async def propose_policy_update(self, new_policy_fragment: dict[str, Any]) -> str:
        """
        Phase 89: Initiates a consensus-based policy update across all swarms.
        """
        from src.governance.consensus import get_consensus_engine

        engine = get_consensus_engine()

        proposal_id = await engine.propose(proposal_type="policy_update", content=new_policy_fragment)

        logger.info(f"PHASE 89: Policy update proposal '{proposal_id}' initiated.")
        return proposal_id

    async def apply_approved_policy(self, proposal_id: str) -> bool:
        """
        Applies a policy update if consensus has been reached.
        """
        from src.governance.consensus import ConsensusStatus, get_consensus_engine

        engine = get_consensus_engine()

        proposal = await engine.get_proposal(proposal_id)
        if not proposal or proposal.status != ConsensusStatus.APPROVED:
            logger.warning(f"Cannot apply policy: Proposal {proposal_id} not approved or not found.")
            return False

        # Merge approved fragment into local policy
        if self.local_policy_path.exists():
            with open(self.local_policy_path, encoding="utf-8") as f:
                current_policy = json.load(f)
        else:
            current_policy = {}

        # Simple deep merge for this example
        for key, value in proposal.content.items():
            if isinstance(value, dict) and key in current_policy:
                current_policy[key].update(value)
            else:
                current_policy[key] = value

        with open(self.local_policy_path, "w", encoding="utf-8") as f:
            json.dump(current_policy, f, indent=2)

        logger.info(f"PHASE 89: Approved policy from proposal {proposal_id} applied locally.")
        self.load_policies()  # Refresh
        return True


# Singleton
_POLICY_MANAGER = None


def get_shared_policy_manager() -> SharedPolicyManager:
    global _POLICY_MANAGER
    if _POLICY_MANAGER is None:
        _POLICY_MANAGER = SharedPolicyManager()
        _POLICY_MANAGER.load_policies()
    return _POLICY_MANAGER
