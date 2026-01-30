import asyncio
import json
from pathlib import Path

import pytest

from src.sovereignty_engine import DecentralizedSovereignMesh, get_sovereignty_engine

MESH_PATH = Path("config/test_integrity_mesh.json")


@pytest.fixture
def test_engine():
    engine = get_sovereignty_engine()
    # Reset mesh for testing
    if MESH_PATH.exists():
        MESH_PATH.unlink()
    engine.mesh_path = MESH_PATH
    engine.mesh = DecentralizedSovereignMesh(MESH_PATH)
    return engine


@pytest.mark.asyncio
async def test_l2_integrity_check(test_engine):
    # 1. Create a valid chain
    await test_engine.update_swarm_policy("integrity_test_swarm", {"mode": "valid"})
    assert test_engine.mesh.verify_chain_integrity() is True

    # 2. Tamper with the chain (corrupt a previous block hash)
    # This requires direct manipulation of the chain list
    test_engine.mesh.chain[0].hash = "deadbeef"

    # 3. Verify integrity check fails
    assert test_engine.mesh.verify_chain_integrity() is False


@pytest.mark.asyncio
async def test_atomic_save(test_engine):
    # 1. Trigger a save
    await test_engine.update_swarm_policy("save_test_swarm", {"mode": "saved"})

    # Wait briefly for the threaded save to complete
    await asyncio.sleep(0.5)

    # 2. Verify file exists and is valid JSON
    assert MESH_PATH.exists()
    content = MESH_PATH.read_text(encoding="utf-8")
    data = json.loads(content)
    assert "chain" in data
    assert len(data["chain"]) > 1


@pytest.fixture(autouse=True)
def cleanup():
    yield
    if MESH_PATH.exists():
        MESH_PATH.unlink()
