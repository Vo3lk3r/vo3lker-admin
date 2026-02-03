import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.security.quantum_resilience import get_quantum_manager
from src.shared_state import RedisBackend


@pytest.mark.asyncio
async def test_quantum_resilience_manager_encryption_decryption():
    """Test that QuantumResilienceManager can encrypt and decrypt data correctly."""
    manager = get_quantum_manager()
    test_data = {"key": "value", "nested": {"list": [1, 2, 3]}}

    encrypted = manager.encrypt_data(test_data)
    assert isinstance(encrypted, str)
    assert encrypted != json.dumps(test_data)

    decrypted = manager.decrypt_data(encrypted)
    assert decrypted == test_data


@pytest.mark.asyncio
async def test_redis_backend_quantum_resilient_ops():
    """Test that RedisBackend uses quantum encryption for set/load."""
    # Mock Redis
    mock_redis = MagicMock()  # Use MagicMock as Redis client often has sync methods like pipeline()
    backend = RedisBackend()
    backend._redis = mock_redis
    backend._ensure_redis = AsyncMock(return_value=True)  # Ensure it reports as connected
    backend._key_prefix = "test_vo3lkr"

    # Test set()
    mock_pipeline = MagicMock()
    mock_redis.pipeline.return_value = mock_pipeline
    test_key = "secret_key"
    test_value = "super_secret_value"
    await backend.set(test_key, test_value)

    # Verify pipeline set was called with encrypted value
    args, kwargs = mock_pipeline.set.call_args
    redis_key, encrypted_val = args
    assert redis_key == "test_vo3lkr:secret_key"

    manager = get_quantum_manager()
    decrypted_val = manager.decrypt_data(encrypted_val)
    assert decrypted_val == test_value

    # Verify Pub/Sub was called via pipeline with encrypted update
    args, kwargs = mock_pipeline.publish.call_args
    channel, encrypted_update = args
    assert channel == "test_vo3lkr:updates"

    decrypted_update = manager.decrypt_data(encrypted_update)
    assert decrypted_update["key"] == test_key
    assert decrypted_update["value"] == test_value

    # Verify pipeline execution
    mock_pipeline.execute.assert_called_once()


@pytest.mark.asyncio
async def test_redis_backend_load_with_decryption():
    """Test that RedisBackend.load() correctly decrypts data."""
    mock_redis = MagicMock()
    # Mock awaited methods to return awaitables
    mock_redis.keys = AsyncMock(return_value=["test_vo3lkr:app.config.api_key"])
    mock_redis.get = AsyncMock()

    backend = RedisBackend()
    backend._redis = mock_redis
    backend._ensure_redis = AsyncMock(return_value=True)  # Added to ensure it doesn't return early
    backend._key_prefix = "test_vo3lkr"

    manager = get_quantum_manager()
    test_key = "app.config.api_key"
    test_val = "sk-12345"
    encrypted_val = manager.encrypt_data(test_val)

    # Setup mock responses
    mock_redis.keys.return_value = ["test_vo3lkr:app.config.api_key"]
    mock_redis.get.return_value = encrypted_val

    await backend.load()

    # Verify local cache was updated correctly
    assert backend.get("app.config.api_key") == test_val

    # Test legacy fallback
    legacy_key = "legacy.data"
    legacy_val = {"old": "school"}
    mock_redis.keys.return_value = ["test_vo3lkr:legacy.data"]
    mock_redis.get.return_value = json.dumps(legacy_val)

    await backend.load()
    assert backend.get("legacy.data") == legacy_val


@pytest.mark.asyncio
async def test_remote_proxy_encryption():
    """Test that RemoteAgentProxy encrypts input data."""
    from unittest.mock import patch

    from src.agents.base import AgentConfig
    from src.agents.remote_proxy import RemoteAgentProxy

    config = AgentConfig(name="test_agent", agent_type="generalist")
    proxy = RemoteAgentProxy(config, repo_path=Path("."))

    test_input = {"cmd": "hello"}

    # Mock subprocess creation
    with patch("asyncio.create_subprocess_exec") as mock_exec:
        mock_process = AsyncMock()
        mock_process.communicate.return_value = (b'{"status": "success", "output": "ok"}', b"")
        mock_process.returncode = 0
        mock_exec.return_value = mock_process

        await proxy._execute(test_input)

        # Verify call arguments
        args, kwargs = mock_exec.call_args
        # args[0] is 'python', args[1] is '-m', etc.
        # Find --encrypted-input
        try:
            encrypted_idx = args.index("--encrypted-input")
            encrypted_val = args[encrypted_idx + 1]

            manager = get_quantum_manager()
            decrypted_input = manager.decrypt_data(encrypted_val)
            assert decrypted_input == test_input
        except (ValueError, IndexError):
            pytest.fail("--encrypted-input not found in command args")
