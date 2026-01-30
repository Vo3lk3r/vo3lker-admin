"""
Sovereignty Engine - Autonomous Swarm Governance for Phase 100.

This module implements the Sovereignty Engine, which allows individual swarms
to manage their own policies, membership, and internal governance autonomously.
"""

from __future__ import annotations

import datetime
import hashlib
import json
from pathlib import Path
from typing import Any

from src.logging_config import get_logger
from src.shared_state import get_shared_state_manager

logger = get_logger(__name__)


class SovereignBlock:
    """A block in the Decentralized Sovereign Mesh (L2)."""

    def __init__(self, index: int, transactions: list[dict[str, Any]], previous_hash: str):
        self.index = index
        self.timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
        self.transactions = transactions
        self.previous_hash = previous_hash
        self.hash = self._calculate_hash()

    def _calculate_hash(self) -> str:
        block_string = json.dumps(
            {
                "index": self.index,
                "timestamp": self.timestamp,
                "transactions": self.transactions,
                "previous_hash": self.previous_hash,
            },
            sort_keys=True,
        )
        return hashlib.sha256(block_string.encode()).hexdigest()

    def to_dict(self) -> dict[str, Any]:
        return {
            "index": self.index,
            "timestamp": self.timestamp,
            "transactions": self.transactions,
            "previous_hash": self.previous_hash,
            "hash": self.hash,
        }


class DecentralizedSovereignMesh:
    """
    Decentralized Sovereign Mesh (L2) for Phase 101+.
    Simulates a blockchain layer for verifiable swarm governance.
    """

    def __init__(self, storage_path: Path):
        self.storage_path = storage_path
        self.chain: list[SovereignBlock] = []
        self.policies: dict[str, Any] = {}
        self.state_roots: dict[str, str] = {}
        self._load_mesh()

    def _load_mesh(self):
        if self.storage_path.exists():
            try:
                data = json.loads(self.storage_path.read_text(encoding="utf-8"))
                # Reconstruct chain
                for block_data in data.get("chain", []):
                    block = SovereignBlock(
                        index=block_data["index"],
                        transactions=block_data["transactions"],
                        previous_hash=block_data["previous_hash"],
                    )
                    block.timestamp = block_data["timestamp"]
                    block.hash = block_data["hash"]
                    self.chain.append(block)
                self.policies = data.get("policies", {})
                self.state_roots = data.get("state_roots", {})
            except Exception as e:
                logger.error(f"L2 Mesh load error: {e}")
                self._init_genesis()
        else:
            self._init_genesis()

    def _init_genesis(self):
        genesis_block = SovereignBlock(0, [{"action": "GENESIS", "details": "Sovereign Mesh Initialized"}], "0")
        self.chain = [genesis_block]
        self._save_mesh()

    def _save_mesh(self):
        """Saves mesh to disk using atomic write-then-move pattern."""
        import os
        import threading
        from contextlib import suppress

        def _do_save():
            temp_path = self.storage_path.with_suffix(".tmp")
            try:
                self.storage_path.parent.mkdir(parents=True, exist_ok=True)
                data = {
                    "chain": [b.to_dict() for b in self.chain],
                    "policies": self.policies,
                    "state_roots": self.state_roots,
                    "latest_block_hash": self.chain[-1].hash,
                }
                content = json.dumps(data, indent=2)
                temp_path.write_text(content, encoding="utf-8")

                if os.name == "nt":
                    # Windows requires removing target if it exists
                    if self.storage_path.exists():
                        os.replace(str(temp_path), str(self.storage_path))
                    else:
                        os.rename(str(temp_path), str(self.storage_path))
                else:
                    os.rename(str(temp_path), str(self.storage_path))
            except Exception as e:
                logger.error(f"L2 Mesh save error: {e}")
                if temp_path.exists():
                    with suppress(OSError):
                        temp_path.unlink()

        # Execute in a separate thread to avoid blocking
        threading.Thread(target=_do_save, daemon=True).start()

    def verify_chain_integrity(self) -> bool:
        """Verifies the integrity of the entire L2 chain."""
        for i in range(1, len(self.chain)):
            current = self.chain[i]
            previous = self.chain[i - 1]

            # Check hash link
            if current.previous_hash != previous.hash:
                logger.error(f"Integrity error at block {i}: previous_hash mismatch")
                return False

            # Re-calculate and check hash
            if current.hash != current._calculate_hash():
                logger.error(f"Integrity error at block {i}: hash mismatch")
                return False

        return True

    def add_transaction(self, tx_type: str, details: Dict[str, Any]):
        """Adds a transaction and mines a new block on L2."""
        tx = {
            "type": tx_type,
            "details": details,
            "tx_id": hashlib.sha256(f"{datetime.datetime.now().timestamp()}{tx_type}".encode()).hexdigest()[:16],
        }

        # Update state based on transaction type
        if tx_type == "POLICY_UPDATE":
            swarm_id = details.get("swarm_id")
            if swarm_id:
                self.policies[swarm_id] = details.get("new_policy")
        elif tx_type == "STATE_ANCHOR":
            engine_name = details.get("engine")
            state_hash = details.get("state_hash")
            if engine_name and state_hash:
                self.state_roots[engine_name] = state_hash
        elif tx_type == "GOVERNANCE_ACTION":
            # Phase 101: Track specific governance decisions
            pass

        new_block = SovereignBlock(len(self.chain), [tx], self.chain[-1].hash)
        self.chain.append(new_block)
        self._save_mesh()
        return tx["tx_id"], new_block.hash


class SovereigntyEngine:
    """Engine for managing autonomous swarm sovereignty via L2 Mesh."""

    def __init__(self, policy_file: Path | None = None):
        self.state_manager = get_shared_state_manager()
        self.sovereignty_log_path = Path("output/sovereignty_log.jsonl")
        self.mesh_path = Path("config/sovereign_mesh.json")
        if policy_file:
            # Override mesh path for testing if policy_file provided (using parent dir)
            self.mesh_path = policy_file.parent / "sovereign_mesh.json"
        self.mesh = DecentralizedSovereignMesh(self.mesh_path)

    async def get_swarm_policy(self, swarm_id: str) -> dict[str, Any]:
        """Retrieves the autonomous policy for a specific swarm from L2."""
        return self.mesh.policies.get(swarm_id, self._get_default_policy())

    async def update_swarm_policy(self, swarm_id: str, new_policy: dict[str, Any]) -> bool:
        """Updates the autonomous policy via L2 Transaction."""
        logger.info(f"L2 Sovereign policy update for swarm: {swarm_id}")

        tx_id, block_hash = self.mesh.add_transaction("POLICY_UPDATE", {"swarm_id": swarm_id, "new_policy": new_policy})

        self._log_sovereignty_action(
            swarm_id, "L2_POLICY_UPDATE", {"tx_id": tx_id, "block_hash": block_hash, "policy": new_policy}
        )
        return True

    async def validate_action(self, swarm_id: str, action: str, details: dict[str, Any]) -> bool:
        """Validates an action against the swarm's L2 sovereign policies."""
        policy = await self.get_swarm_policy(swarm_id)

        allowed_actions = policy.get("allowed_actions", [])
        if action not in allowed_actions:
            logger.warning(f"Sovereign block: Action '{action}' not allowed for swarm '{swarm_id}'")
            return False

        if "resource_usage" in details:
            max_tokens = policy.get("max_tokens_per_run", 5000)
            if details["resource_usage"].get("total_tokens", 0) > max_tokens:
                logger.warning(f"Sovereign block: Resource limit exceeded for swarm '{swarm_id}'")
                return False

        return True

    async def anchor_state(self, state_key: str, state_hash: str) -> dict[str, Any]:
        """
        Anchors a single state to the Decentralized Sovereign Mesh (L2).
        Convenience method for Phase 100/120 integration.
        """
        tx_id, block_hash = self.mesh.add_transaction("STATE_ANCHOR", {"engine": state_key, "state_hash": state_hash})

        timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
        receipt = {
            "timestamp": timestamp,
            "state_key": state_key,
            "state_hash": state_hash,
            "tx_id": tx_id,
            "block_hash": block_hash,
            "status": "anchored_to_l2",
        }

        logger.info(f"State '{state_key}' Anchored to L2: Block {self.mesh.chain[-1].index}")
        self._log_sovereignty_action(state_key, "L2_STATE_ANCHOR", receipt)
        return receipt

    async def anchor_global_state(self, states: dict[str, Any]) -> dict[str, Any]:
        """
        Anchors the aggregated state to the Decentralized Sovereign Mesh (L2).
        Phase 101+: verifiable ecosystem sovereignty.
        """
        anchors = []
        for engine_name, state_data in states.items():
            state_str = json.dumps(state_data, sort_keys=True)
            state_hash = hashlib.sha256(state_str.encode()).hexdigest()

            tx_id, block_hash = self.mesh.add_transaction(
                "STATE_ANCHOR", {"engine": engine_name, "state_hash": state_hash}
            )

            anchors.append({"engine": engine_name, "tx_id": tx_id, "block_hash": block_hash})

        timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
        anchor_receipt = {
            "timestamp": timestamp,
            "l2_anchors": anchors,
            "latest_block": self.mesh.chain[-1].hash,
            "status": "anchored_to_l2_mesh",
        }

        logger.info(f"Global State Anchored to L2: Block {self.mesh.chain[-1].index}")
        self._log_sovereignty_action("global_l2_backbone", "L2_STATE_ANCHOR", anchor_receipt)

        return anchor_receipt

    async def verify_governance(self, swarm_id: str) -> dict[str, Any]:
        """Verifies the current governance state against L2 chain integrity."""
        integrity_ok = self.mesh.verify_chain_integrity()
        return {
            "swarm_id": swarm_id,
            "l2_synced": True,
            "l2_integrity": integrity_ok,
            "block_height": len(self.mesh.chain),
            "latest_hash": self.mesh.chain[-1].hash,
            "policy_verifiable": swarm_id in self.mesh.policies,
        }

    def _get_default_policy(self) -> dict[str, Any]:
        """Returns the default sovereign policy."""
        return {
            "name": "Default Sovereign Policy",
            "allowed_actions": ["tool_use", "market_trade", "consensus_vote", "maintenance", "agent_execution"],
            "max_tokens_per_run": 5000,
            "governance_mode": "autonomous",
            "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }

    def _log_sovereignty_action(self, swarm_id: str, action: str, details: dict[str, Any]):
        """Logs a sovereignty action to a persistent log file."""
        log_entry = {
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "swarm_id": swarm_id,
            "action": action,
            "details": details,
        }
        try:
            self.sovereignty_log_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.sovereignty_log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(log_entry) + "\n")
        except Exception as e:
            logger.error(f"Failed to log sovereignty action: {e}")


_engine = None


def get_sovereignty_engine() -> SovereigntyEngine:
    global _engine
    if _engine is None:
        _engine = SovereigntyEngine()
    return _engine


def reset_sovereignty_engine() -> None:
    """Resets the global sovereignty engine singleton. Primarily for testing."""
    global _engine
    _engine = None
