import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

from src.config import settings
from src.logging_config import get_logger
from src.memory.manager import get_memory_manager
from src.shared_state import get_shared_state_manager

logger = get_logger(__name__)


class ConsensusStatus(Enum):
    PROPOSED = "proposed"
    VOTING = "voting"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"


@dataclass
class Proposal:
    id: str
    initiator_repo: str
    type: str  # e.g., "policy_update", "global_halt", "resource_allocation"
    content: dict[str, Any]
    status: ConsensusStatus = ConsensusStatus.PROPOSED
    votes: dict[str, bool] = field(default_factory=dict)  # repo_name -> approved
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    expires_at: str | None = None


class ConsensusEngine:
    """
    Phase 89: Multi-Repo Swarm Consensus & Governance.
    Facilitates agreement between autonomous swarms across federated repositories.
    """

    def __init__(self):
        self.repo_name = settings.repo_root.name
        self.memory = get_memory_manager()
        self.state = get_shared_state_manager()
        self.proposals_dir = settings.repo_root / "output" / "consensus"
        self.proposals_dir.mkdir(parents=True, exist_ok=True)

    async def propose(self, proposal_type: str, content: dict[str, Any], timeout_hours: int = 24) -> str:
        """Proposes a change to all federated swarms."""
        proposal_id = str(uuid.uuid4())[:8]
        expires_at = datetime.now().isoformat()  # Simplified for now

        proposal = Proposal(
            id=proposal_id, initiator_repo=self.repo_name, type=proposal_type, content=content, expires_at=expires_at
        )

        await self._save_proposal(proposal)
        self._publish_to_mesh(proposal)

        logger.info(f"PHASE 89: Proposal '{proposal_id}' ({proposal_type}) initiated by {self.repo_name}.")
        return proposal_id

    async def cast_vote(self, proposal_id: str, approve: bool) -> bool:
        """Casts a vote for a proposal from another repo."""
        proposal = await self.get_proposal(proposal_id)
        if not proposal:
            logger.warning(f"Proposal {proposal_id} not found for voting.")
            return False

        if proposal.status not in [ConsensusStatus.PROPOSED, ConsensusStatus.VOTING]:
            logger.warning(f"Proposal {proposal_id} is no longer in voting phase.")
            return False

        proposal.votes[self.repo_name] = approve
        await self._save_proposal(proposal)
        self._publish_to_mesh(proposal)

        logger.info(f"PHASE 89: {self.repo_name} voted {'YES' if approve else 'NO'} on proposal {proposal_id}.")
        return True

    async def check_consensus(self, proposal_id: str) -> bool:
        """Checks if a consensus has been reached for a proposal."""
        proposal = await self.get_proposal(proposal_id)
        if not proposal:
            return False

        # Consensus logic: Simple majority of federated repos
        total_repos = len(settings.federated_repos) + 1  # +1 for local
        required_votes = (total_repos // 2) + 1

        approvals = sum(1 for v in proposal.votes.values() if v is True)

        if approvals >= required_votes:
            proposal.status = ConsensusStatus.APPROVED
            await self._save_proposal(proposal)
            logger.info(
                f"PHASE 89: Consensus REACHED for proposal {proposal_id} ({approvals}/{total_repos} approvals)."
            )
            return True

        # Check for rejection
        rejections = sum(1 for v in proposal.votes.values() if v is False)
        if rejections > (total_repos - required_votes):
            proposal.status = ConsensusStatus.REJECTED
            await self._save_proposal(proposal)
            logger.info(f"PHASE 89: Consensus REJECTED for proposal {proposal_id} ({rejections} rejections).")
            return False

        return False

    async def get_proposal(self, proposal_id: str) -> Proposal | None:
        """Retrieves a proposal from local storage or federated mesh."""
        # 1. Check local
        local_path = self.proposals_dir / f"{proposal_id}.json"
        if local_path.exists():
            return self._load_proposal(local_path)

        # 2. Check federated repos
        for repo_path in settings.federated_repos:
            remote_path = repo_path / "output" / "consensus" / f"{proposal_id}.json"
            if remote_path.exists():
                return self._load_proposal(remote_path)

        return None

    async def list_proposals(self) -> list[Proposal]:
        """Lists all known proposals from local and federated repos."""
        proposals = []
        seen_ids = set()

        # 1. Local
        for p_file in self.proposals_dir.glob("*.json"):
            try:
                p = self._load_proposal(p_file)
                if p.id not in seen_ids:
                    proposals.append(p)
                    seen_ids.add(p.id)
            except Exception as e:
                logger.warning(f"Failed to load local proposal {p_file}: {e}")

        # 2. Federated
        for repo_path in settings.federated_repos:
            remote_dir = repo_path / "output" / "consensus"
            if remote_dir.exists():
                for p_file in remote_dir.glob("*.json"):
                    try:
                        p = self._load_proposal(p_file)
                        if p.id not in seen_ids:
                            proposals.append(p)
                            seen_ids.add(p.id)
                    except Exception:
                        continue

        return proposals

    async def _save_proposal(self, proposal: Proposal):
        path = self.proposals_dir / f"{proposal.id}.json"
        data = proposal.__dict__.copy()
        # Convert Enum to string for JSON serialization
        if isinstance(data["status"], ConsensusStatus):
            data["status"] = data["status"].value

        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def _load_proposal(self, path: Path) -> Proposal:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
            # Convert status string back to Enum
            data["status"] = ConsensusStatus(data["status"])
            return Proposal(**data)

    def _publish_to_mesh(self, proposal: Proposal):
        """Publishes the proposal status to the Federated Memory Mesh."""
        # ChromaDB metadata doesn't support nested dicts, so we stringify votes
        metadata = {
            "type": "consensus_proposal",
            "proposal_id": proposal.id,
            "initiator": proposal.initiator_repo,
            "status": proposal.status.value,
            "votes": json.dumps(proposal.votes),
        }
        self.memory.add(
            content=f"CONSENSUS PROPOSAL: {proposal.type} | Status: {proposal.status.value}", metadata=metadata
        )


# Singleton
_CONSENSUS_ENGINE = None


def get_consensus_engine() -> ConsensusEngine:
    global _CONSENSUS_ENGINE
    if _CONSENSUS_ENGINE is None:
        _CONSENSUS_ENGINE = ConsensusEngine()
    return _CONSENSUS_ENGINE
