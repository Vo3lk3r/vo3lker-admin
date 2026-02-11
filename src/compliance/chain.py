import hashlib
import json
from datetime import datetime


def _compute_hash(data: dict) -> str:
    """Compute deterministic SHA256 for a dict."""
    s = json.dumps(data, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def build_chain(inventory_obj: dict, case_id: str = None) -> dict:
    """
    Build a chain-of-custody structure for the given inventory.
    Follows the Sovereign Mesh blockchain-style schema.
    """
    payload = inventory_obj if isinstance(inventory_obj, dict) else {}
    normalized_case_id = None if case_id is None else str(case_id)
    blocks = []

    # 1. Genesis Block
    genesis_tx = {
        "action": "GENESIS",
        "details": "Compliance Chain Initialized",
    }
    genesis_block = {
        "index": 0,
        "timestamp": datetime.now().isoformat(),
        "transactions": [genesis_tx],
        "previous_hash": "0",
    }
    genesis_block["hash"] = _compute_hash(genesis_block)
    blocks.append(genesis_block)

    # 2. State Anchor Block for Inventory
    # Compute a summary hash of the inventory
    entries = payload.get("entries", [])
    if not isinstance(entries, list):
        entries = []
    inventory_summary = {
        "entries_count": len(entries),
        "created_at": payload.get("created_at"),
        "version": payload.get("version"),
    }
    inventory_hash = _compute_hash(payload)

    anchor_tx = {
        "type": "STATE_ANCHOR",
        "details": {
            "case_id": normalized_case_id,
            "inventory_summary": inventory_summary,
            "inventory_hash": inventory_hash,
        },
        "tx_id": hashlib.sha256(f"{normalized_case_id}-{inventory_hash}".encode()).hexdigest()[:16],
    }

    anchor_block = {
        "index": 1,
        "timestamp": datetime.now().isoformat(),
        "transactions": [anchor_tx],
        "previous_hash": blocks[-1]["hash"],
    }
    anchor_block["hash"] = _compute_hash(anchor_block)
    blocks.append(anchor_block)

    return {
        "chain": blocks,
        "metadata": {
            "case_id": normalized_case_id,
            "total_blocks": len(blocks),
            "last_updated": datetime.now().isoformat(),
        },
    }
