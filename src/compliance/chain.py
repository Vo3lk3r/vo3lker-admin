"""
Chain of custody tracking for compliance evidence.
"""

from __future__ import annotations

from typing import Any


def build_chain(inventory_obj: dict[str, Any]) -> dict[str, Any]:
    """
    Build chain of custody from inventory data.

    Args:
        inventory_obj: Inventory object from build_inventory

    Returns:
        Chain of custody JSON object
    """
    chain_payload = {
        "schema_version": "1.0",
        "type": "chain_of_custody",
        "inventory_hash": inventory_obj.get("hash", ""),
        "artifacts": [],
    }

    # Build artifact list from inventory
    for artifact_group in inventory_obj.get("artifacts", {}).values():
        if isinstance(artifact_group, list):
            for artifact in artifact_group:
                if isinstance(artifact, dict):
                    chain_payload["artifacts"].append(
                        {
                            "path": artifact.get("path", ""),
                            "sha256": artifact.get("sha256", ""),
                            "bytes": artifact.get("bytes", 0),
                        }
                    )

    return chain_payload


__all__ = ["build_chain"]
