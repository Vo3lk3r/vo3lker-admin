import asyncio
import json
import os
import shutil
from pathlib import Path
from unittest.mock import MagicMock, patch

from src.agents.knowledge_mesh import KnowledgeMeshEngine
from src.context_provider import GlobalContextProvider


async def verify_phase_88():
    print("--- Verifying Phase 88: Multi-Repo Intelligence Sync & Federated Memory Mesh ---")

    # 1. Setup mock remote repository
    print("\n1. Simulating remote repository patterns...")
    repo_root = Path(os.getcwd())
    remote_repo_path = repo_root / "tests" / "mock_remote_repo"
    remote_mesh_dir = remote_repo_path / "output" / "knowledge_mesh"
    remote_mesh_dir.mkdir(parents=True, exist_ok=True)

    remote_patterns = [
        {
            "id": "remote_pattern_101",
            "pattern_type": "Encryption Standard",
            "description": "Remote insight: Use RSA-4096 for key exchange.",
            "metadata": {"source": "SecurityAgent", "version": "2.0"},
            "confidence": 0.99,
        }
    ]

    with open(remote_mesh_dir / "local_patterns.json", "w", encoding="utf-8") as f:
        json.dump(remote_patterns, f, indent=2)

    # 2. Setup mock settings
    mock_settings = MagicMock()
    mock_settings.federated_repos = [remote_repo_path]
    mock_settings.repo_root = repo_root
    mock_settings.output_dir = repo_root / "output"

    # 3. Initialize components with mock settings
    with (
        patch("src.agents.knowledge_mesh.settings", mock_settings),
        patch("src.context_provider.settings", mock_settings),
    ):
        # Re-initialize to pick up mock settings if necessary
        # KnowledgeMeshEngine is a singleton, so we might need to reset it or just patch the settings it uses
        mesh = KnowledgeMeshEngine()
        mesh._initialized = False  # Force re-init if needed
        mesh.__init__()

        context_provider = GlobalContextProvider()

        # 4. Publish local knowledge
        print("\n4. Publishing local knowledge...")
        await mesh.publish_knowledge(
            swarm_id="local_swarm_01",
            concept="GDPR Encryption",
            data={"algorithm": "AES-256", "compliant": True},
            confidence=0.95,
        )

        # 5. Query the mesh (should include federated results)
        print("\n5. Querying Federated Knowledge Mesh for 'Encryption'...")
        results = await mesh.query_mesh("Encryption", min_confidence=0.5)

        print(f"Found {len(results)} nodes:")
        for node in results:
            print(f" - [{node.source_repo}] {node.concept}: {node.pattern_data} (Conf: {node.confidence})")

        local_found = any(node.source_repo == "local" for node in results)
        remote_found = any(node.source_repo == "mock_remote_repo" for node in results)

        if local_found and remote_found:
            print("SUCCESS: Federated knowledge mesh retrieved both local and remote insights.")
        else:
            print(f"FAIL: Missing results. Local: {local_found}, Remote: {remote_found}")

        # 6. Verify GlobalContextProvider aggregation
        print("\n6. Verifying GlobalContextProvider context aggregation...")
        context = await context_provider.get_context("Encryption")

        # Format manually to avoid potential issues with singleton provider
        formatted = context_provider.format_context_for_prompt(context)

        print("\nFormatted Context Output:")
        print("-" * 30)
        print(formatted)
        print("-" * 30)

        if "Federated Intelligence (Knowledge Mesh):" in formatted and "mock_remote_repo" in formatted:
            print("SUCCESS: GlobalContextProvider correctly aggregated federated mesh data.")
        else:
            print("FAIL: GlobalContextProvider missing federated mesh data.")

    # Cleanup
    if remote_repo_path.exists():
        shutil.rmtree(remote_repo_path)
    print("\nCleanup complete.")


if __name__ == "__main__":
    asyncio.run(verify_phase_88())
