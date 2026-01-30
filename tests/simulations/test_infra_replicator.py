import asyncio
import json
from pathlib import Path

from src.agents.infra_replicator import InfraReplicator
from src.logging_config import get_logger

logger = get_logger(__name__)


async def test_infra_replication():
    logger.info("Starting Phase 150: InfraReplicator Test...")

    replicator = InfraReplicator()

    # 1. Detect Environment
    logger.info("Testing Environment Detection...")
    env = replicator.detect_environment()
    assert "os" in env
    assert "directories" in env
    logger.info(f"Detected OS: {env['os']}")

    # 2. Generate Manifest
    logger.info("Testing Manifest Generation...")
    manifest_path = await replicator.generate_replication_manifest()
    assert Path(manifest_path).exists()

    with open(manifest_path, encoding="utf-8") as f:
        manifest = json.load(f)
        assert manifest["phase"] == "150"
        assert "source_environment" in manifest
    logger.info(f"Manifest generated successfully at {manifest_path}")

    # 3. Propose Replication Plan
    logger.info("Testing Replication Plan Proposal (Linux)...")
    plan = await replicator.propose_replication_plan(target_os="linux")
    assert plan is not None
    assert "pip install" in plan.lower() or "requirements.txt" in plan.lower()
    logger.info("Replication Plan (Linux) generated successfully.")

    # 4. Suggest and Execute Replication (Local Dir)
    logger.info("Testing Local Infrastructure Replication (Directory)...")
    test_dir = Path("docs/tests/infra_test_dir")
    if test_dir.exists():
        import shutil

        shutil.rmtree(test_dir)

    details = {"path": str(test_dir)}
    rep_id = replicator.suggest_replication("directory", details, "TestRunner")
    success = await replicator.execute_replication(rep_id)

    assert success
    assert test_dir.exists()
    logger.info(f"Successfully replicated local directory: {test_dir}")

    logger.info("PHASE 150: InfraReplicator Test PASSED!")


if __name__ == "__main__":
    asyncio.run(test_infra_replication())
