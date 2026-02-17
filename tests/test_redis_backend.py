import asyncio
import json
from dataclasses import replace
from unittest.mock import patch

import pytest

from src.shared_state import RedisBackend, SharedStateManager


@pytest.mark.asyncio
async def test_redis_backend_logic():
    print("\n--- Testing Redis Backend Logic (FakeRedis) ---")

    import fakeredis.aioredis

    from src.config import get_settings

    fake_redis = fakeredis.aioredis.FakeRedis(decode_responses=True)

    mock_settings = replace(
        get_settings(),
        state_backend="redis",
        redis_url="redis://localhost:6379",
        state_encryption_enabled=False,
        app_env="test",
    )

    with (
        patch("redis.asyncio.Redis", return_value=fake_redis),
        patch("redis.asyncio.connection.ConnectionPool.from_url", return_value=None),
        patch("src.shared_state.get_settings", return_value=mock_settings),
    ):
        backend = RedisBackend(redis_url="redis://localhost:6379")
        await backend._ensure_redis()

        # 1. Set key
        await backend.set("test.key", {"data": 123})

        # 2. Get key (from cache)
        val = backend.get("test.key")
        assert val == {"data": 123}

        # 3. Check Redis content
        redis_val = await fake_redis.get("vo3lkr:state:test.key")
        assert json.loads(redis_val) == {"data": 123}

        # 4. Load from Redis (simulating another process update)
        await fake_redis.set("vo3lkr:state:other.key", json.dumps("hello"))
        await backend.load()
        assert backend.get("other.key") == "hello"
        assert backend.get("test.key") == {"data": 123}

        print("SUCCESS: Redis backend logic verified with FakeRedis!")
        await backend.close()


@pytest.mark.asyncio
async def test_shared_state_manager_with_redis():
    print("\n--- Testing SharedStateManager with Redis Backend ---")

    import fakeredis.aioredis

    from src.config import get_settings

    fake_redis = fakeredis.aioredis.FakeRedis(decode_responses=True)

    mock_settings = replace(
        get_settings(),
        state_backend="redis",
        redis_url="redis://localhost:6379",
        state_encryption_enabled=False,
        app_env="test",
    )

    with (
        patch("redis.asyncio.Redis", return_value=fake_redis),
        patch("redis.asyncio.connection.ConnectionPool.from_url", return_value=None),
        patch("src.shared_state.get_settings", return_value=mock_settings),
    ):
        backend = RedisBackend(redis_url="redis://localhost:6379")
        manager = SharedStateManager(backend=backend)

        # 1. Set state via manager
        await manager.set("user.name", "Volker", agent_name="test_agent")

        # 2. Verify state
        assert manager.get("user.name") == "Volker"

        # 3. Check history
        history = manager.get_history()
        assert len(history) >= 1
        assert history[-1].agent_name == "test_agent"
        assert "Updated user.name" in history[-1].change_summary

        print("SUCCESS: SharedStateManager integration with Redis verified!")
        await manager.close()


@pytest.mark.asyncio
async def test_redis_patch_and_publish():
    print("\n--- Testing Redis Patch and Publish ---")
    import fakeredis.aioredis

    from src.config import get_settings

    fake_redis = fakeredis.aioredis.FakeRedis(decode_responses=True)
    mock_settings = replace(
        get_settings(),
        state_backend="redis",
        redis_url="redis://localhost:6379",
        state_encryption_enabled=False,
        app_env="test",
    )

    with (
        patch("redis.asyncio.Redis", return_value=fake_redis),
        patch("redis.asyncio.connection.ConnectionPool.from_url", return_value=None),
        patch("src.shared_state.get_settings", return_value=mock_settings),
    ):
        backend = RedisBackend(redis_url="redis://localhost:6379")
        await backend._ensure_redis()

        # 1. Test Patch
        await backend.set("config", {"a": 1, "b": 2})
        await backend.patch("config", {"b": 3, "c": 4})

        val = backend.get("config")
        assert val == {"a": 1, "b": 3, "c": 4}

        # Verify in Redis
        redis_val = await fake_redis.get("vo3lkr:state:config")
        assert json.loads(redis_val) == {"a": 1, "b": 3, "c": 4}

        # 2. Test Publish
        with patch.object(fake_redis, "publish", wraps=fake_redis.publish) as mock_publish:
            await backend.publish("test_channel", {"msg": "hello"})
            mock_publish.assert_called_once()
            args, _ = mock_publish.call_args
            assert args[0] == "test_channel"
            assert json.loads(args[1]) == {"msg": "hello"}

        print("SUCCESS: Redis patch and publish verified!")
        await backend.close()


if __name__ == "__main__":
    asyncio.run(test_redis_backend_logic())
    asyncio.run(test_shared_state_manager_with_redis())
