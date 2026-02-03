import asyncio
import json
from unittest.mock import patch

import pytest

from src.shared_state import RedisBackend, SharedStateManager


@pytest.mark.asyncio
async def test_redis_backend_logic():
    print("\n--- Testing Redis Backend Logic (FakeRedis) ---")

    from pathlib import Path

    import fakeredis.aioredis

    from src.config import Settings

    fake_redis = fakeredis.aioredis.FakeRedis(decode_responses=True)

    # Create a mock settings object with encryption disabled
    mock_settings = Settings(
        repo_root=Path("."),
        ssot_root=Path("./docs/ssot"),
        vo3lkr_home=None,
        output_dir=Path("./output"),
        exports_dir=Path("./exports"),
        otlp_endpoint="",
        tracing_enabled=False,
        tracing_service_name="test",
        patch_max_mb=25,
        debug_paths=False,
        no_cache=True,
        evaluation_output=None,
        evaluation_debug=False,
        azure_openai_endpoint=None,
        azure_openai_api_key=None,
        azure_openai_deployment=None,
        azure_openai_api_version="2024-02-15-preview",
        openai_api_key=None,
        eval_max_duration_seconds=300,
        cost_max_input_tokens=3000,
        cost_max_output_tokens=1000,
        state_file=Path("state.json"),
        state_backend="redis",
        redis_url="redis://localhost:6379",
        cost_max_retries=3,
        cost_retry_delay=1.0,
        log_level="INFO",
        log_format="json",
        timezone="UTC",
        app_env="test",
        mcp_server_name="test",
        mcp_server_version="1.0.0",
        self_healing_enabled=True,
        auto_optimize_prompts=False,
        llm_cache_enabled=False,
        llm_cache_semantic_enabled=False,
        llm_cache_path=Path(".cache/test_cache.json"),
        ollama_model="test",
        stress_test_automation_enabled=False,
        stress_test_interval_minutes=60,
        memory_path=Path(".test_db"),
        memory_collection_name="test",
        federated_repos=[],
        data_inbox_dir=Path("data/inbox"),
        data_outbox_dir=Path("data/outbox"),
        connector_system_id="test",
        enabled_connectors=[],
        connector_zip_default=True,
        connector_skip_processed=True,
        telegram_bot_token=None,
        telegram_bot_name=None,
        telegram_chat_id=None,
        dashboard_user="admin",
        dashboard_password="password",
        dashboard_auth_enabled=False,
        denylist=set(),
        denylist_ext=set(),
        mainnet_anchoring_enabled=False,
        maintenance_interval_hours=24,
        sovereign_policy_file=Path("policy.json"),
        stripe_api_key=None,
        admin_override_token="test",
        state_encryption_enabled=False,  # DISABLED FOR TEST
        quantum_secret="test",
        quantum_salt="test",
        youtube_api_key=None,
        tiktok_access_token=None,
        shopify_shop_url=None,
        shopify_access_token=None,
        digistore24_api_key=None,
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

    from pathlib import Path

    import fakeredis.aioredis

    from src.config import Settings

    fake_redis = fakeredis.aioredis.FakeRedis(decode_responses=True)

    # Create a mock settings object with encryption disabled
    mock_settings = Settings(
        repo_root=Path("."),
        ssot_root=Path("./docs/ssot"),
        vo3lkr_home=None,
        output_dir=Path("./output"),
        exports_dir=Path("./exports"),
        otlp_endpoint="",
        tracing_enabled=False,
        tracing_service_name="test",
        patch_max_mb=25,
        debug_paths=False,
        no_cache=True,
        evaluation_output=None,
        evaluation_debug=False,
        azure_openai_endpoint=None,
        azure_openai_api_key=None,
        azure_openai_deployment=None,
        azure_openai_api_version="2024-02-15-preview",
        openai_api_key=None,
        eval_max_duration_seconds=300,
        cost_max_input_tokens=3000,
        cost_max_output_tokens=1000,
        state_file=Path("state.json"),
        state_backend="redis",
        redis_url="redis://localhost:6379",
        cost_max_retries=3,
        cost_retry_delay=1.0,
        log_level="INFO",
        log_format="json",
        timezone="UTC",
        app_env="test",
        mcp_server_name="test",
        mcp_server_version="1.0.0",
        self_healing_enabled=True,
        auto_optimize_prompts=False,
        llm_cache_enabled=False,
        llm_cache_semantic_enabled=False,
        llm_cache_path=Path(".cache/test_cache.json"),
        ollama_model="test",
        stress_test_automation_enabled=False,
        stress_test_interval_minutes=60,
        memory_path=Path(".test_db"),
        memory_collection_name="test",
        federated_repos=[],
        data_inbox_dir=Path("data/inbox"),
        data_outbox_dir=Path("data/outbox"),
        connector_system_id="test",
        enabled_connectors=[],
        connector_zip_default=True,
        connector_skip_processed=True,
        telegram_bot_token=None,
        telegram_bot_name=None,
        telegram_chat_id=None,
        dashboard_user="admin",
        dashboard_password="password",
        dashboard_auth_enabled=False,
        denylist=set(),
        denylist_ext=set(),
        mainnet_anchoring_enabled=False,
        maintenance_interval_hours=24,
        sovereign_policy_file=Path("policy.json"),
        stripe_api_key=None,
        admin_override_token="test",
        state_encryption_enabled=False,  # DISABLED FOR TEST
        quantum_secret="test",
        quantum_salt="test",
        youtube_api_key=None,
        tiktok_access_token=None,
        shopify_shop_url=None,
        shopify_access_token=None,
        digistore24_api_key=None,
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


if __name__ == "__main__":
    asyncio.run(test_redis_backend_logic())
    asyncio.run(test_shared_state_manager_with_redis())
