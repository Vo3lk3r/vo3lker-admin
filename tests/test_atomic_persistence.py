import asyncio
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.shared_state import InMemoryBackend


@pytest.fixture
def mock_settings():
    with patch("src.shared_state.get_settings") as mock:
        settings_mock = MagicMock()
        settings_mock.state_encryption_enabled = False
        mock.return_value = settings_mock
        yield settings_mock


@pytest.mark.asyncio
async def test_atomic_persistence(mock_settings):
    print("\n--- Testing Atomic Persistence (Stress Test) ---")
    state_file = Path("data/stress_test_state.json")
    if state_file.exists():
        state_file.unlink()

    backend = InMemoryBackend(state_file=state_file)

    async def writer(worker_id: int):
        for i in range(50):
            await backend.set(f"worker_{worker_id}", i)
            # No sleep to maximize contention

    # Run many parallel writers
    await asyncio.gather(*(writer(i) for i in range(10)))

    # Wait for background saves to finish and close backend
    await backend.close()

    # Verify file exists and is valid JSON
    assert state_file.exists()
    import json

    with open(state_file, encoding="utf-8") as f:
        data = json.load(f)

    assert len(data) == 10
    print("SUCCESS: Atomic persistence verified under stress!")

    if state_file.exists():
        state_file.unlink()
        if state_file.with_suffix(".json.lock").exists():
            state_file.with_suffix(".json.lock").unlink()


if __name__ == "__main__":
    asyncio.run(test_atomic_persistence())
