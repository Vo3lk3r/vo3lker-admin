import asyncio
import json
from pathlib import Path
from unittest.mock import patch

from src.config import settings
from src.governance.consensus import ConsensusStatus, get_consensus_engine


async def verify_phase_89():
    print("--- Verifying Phase 89: Multi-Repo Swarm Consensus & Governance ---")

    engine = get_consensus_engine()

    # 1. Propose a global policy change
    print("\n1. Initiating global policy proposal...")
    proposal_id = await engine.propose(
        proposal_type="policy_update", content={"cost_limits": {"max_tokens_per_run": 20000}}
    )
    print(f"   Proposal created: {proposal_id}")

    # Verify local file exists
    local_path = settings.repo_root / "output" / "consensus" / f"{proposal_id}.json"
    assert local_path.exists(), "Local proposal file should exist"

    # 2. Simulating remote votes...
    print("\n2. Simulating remote votes...")
    # Mock settings.federated_repos
    with patch("src.governance.consensus.settings") as mock_settings:
        mock_settings.federated_repos = [Path("remote_repo_1"), Path("remote_repo_2")]
        mock_settings.repo_root = settings.repo_root

        # Local vote
        await engine.cast_vote(proposal_id, approve=True)

        # Simulate remote vote
        proposal = await engine.get_proposal(proposal_id)
        proposal.votes["remote_repo_1"] = True
        await engine._save_proposal(proposal)

        print("   Votes cast: Local=YES, remote_repo_1=YES")

        # 3. Check consensus
        print("\n3. Checking consensus status...")
        reached = await engine.check_consensus(proposal_id)

        if reached:
            print(f"   SUCCESS: Consensus reached for proposal {proposal_id}!")
            final_proposal = await engine.get_proposal(proposal_id)
            assert final_proposal.status == ConsensusStatus.APPROVED
        else:
            print("   FAILED: Consensus not reached.")

    # 4. Verify cross-repo retrieval logic
    print("\n4. Verifying cross-repo retrieval logic...")
    # Create a mock remote proposal
    remote_consensus_dir = Path("remote_repo_2/output/consensus")
    remote_consensus_dir.mkdir(parents=True, exist_ok=True)
    remote_proposal_id = "remote-88"
    remote_data = {
        "id": remote_proposal_id,
        "initiator_repo": "remote_repo_2",
        "type": "global_halt",
        "content": {"reason": "Maintenance"},
        "status": "proposed",
        "votes": {},
        "created_at": "2026-01-25T12:00:00",
    }
    with open(remote_consensus_dir / f"{remote_proposal_id}.json", "w") as f:
        json.dump(remote_data, f)

    with patch("src.governance.consensus.settings") as mock_settings_2:
        mock_settings_2.federated_repos = [Path("remote_repo_2")]
        mock_settings_2.repo_root = settings.repo_root
        retrieved = await engine.get_proposal(remote_proposal_id)
        assert retrieved is not None
        assert retrieved.initiator_repo == "remote_repo_2"
        print(f"   SUCCESS: Retrieved remote proposal '{remote_proposal_id}' from federated repo.")

    # Cleanup mock repos
    import shutil

    shutil.rmtree("remote_repo_1", ignore_errors=True)
    shutil.rmtree("remote_repo_2", ignore_errors=True)

    print("\n--- Phase 89 Verification Complete ---")


if __name__ == "__main__":
    asyncio.run(verify_phase_89())
