import asyncio
import json
from pathlib import Path
from unittest.mock import patch

from src.config import settings
from src.governance.consensus import get_consensus_engine
from src.governance.shared_policies import get_shared_policy_manager


async def verify_phase_89_integrated():
    print("--- Verifying Phase 89: Integrated Multi-Repo Swarm Consensus ---")

    policy_manager = get_shared_policy_manager()
    consensus_engine = get_consensus_engine()

    # 1. Propose a policy update via PolicyManager
    print("\n1. Proposing policy update via SharedPolicyManager...")
    new_fragment = {"cost_limits": {"max_tokens_per_run": 25000}}
    proposal_id = await policy_manager.propose_policy_update(new_fragment)
    print(f"   Proposal ID: {proposal_id}")

    # 2. Simulate Consensus (2/3 approvals)
    print("\n2. Simulating consensus for the proposal...")
    with patch("src.governance.consensus.settings") as mock_settings:
        mock_settings.federated_repos = [Path("remote_repo_1"), Path("remote_repo_2")]
        mock_settings.repo_root = settings.repo_root

        # Local vote
        await consensus_engine.cast_vote(proposal_id, approve=True)

        # Remote vote
        proposal = await consensus_engine.get_proposal(proposal_id)
        proposal.votes["remote_repo_1"] = True
        await consensus_engine._save_proposal(proposal)

        # Final consensus check
        await consensus_engine.check_consensus(proposal_id)

    # 3. Apply approved policy
    print("\n3. Applying approved policy locally...")
    success = await policy_manager.apply_approved_policy(proposal_id)

    if success:
        print("   SUCCESS: Policy applied successfully.")
        # Verify local policy file
        with open(policy_manager.local_policy_path) as f:
            updated_policy = json.load(f)
            assert updated_policy["cost_limits"]["max_tokens_per_run"] == 25000
            print(f"   Verified: Local limit is now {updated_policy['cost_limits']['max_tokens_per_run']}")
    else:
        print("   FAILED: Policy not applied.")

    # Cleanup
    import shutil

    shutil.rmtree("remote_repo_1", ignore_errors=True)
    shutil.rmtree("remote_repo_2", ignore_errors=True)
    if policy_manager.local_policy_path.exists():
        # Restore original if needed or just keep it for now
        pass

    print("\n--- Phase 89 Integrated Verification Complete ---")


if __name__ == "__main__":
    asyncio.run(verify_phase_89_integrated())
