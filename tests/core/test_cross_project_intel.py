from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.context_provider import GlobalContextProvider
from src.governance.shared_policies import SharedPolicyManager
from src.memory.manager import MemoryItem


@pytest.fixture
def mock_settings():
    with patch("src.context_provider.settings") as mock:
        mock.repo_root = Path("/local/repo")
        mock.federated_repos = [Path("/external/repo")]
        mock.ssot_root = Path("/local/ssot")
        yield mock


@pytest.fixture
def mock_policy_settings():
    with patch("src.governance.shared_policies.settings") as mock:
        mock.repo_root = Path("/local/repo")
        mock.federated_repos = [Path("/external/repo")]
        yield mock


@pytest.mark.asyncio
async def test_global_context_provider_aggregation(mock_settings):
    # Mock Memory
    mock_memory = MagicMock()
    mock_memory.search.return_value = [
        MemoryItem(content="federated knowledge", metadata={"repo": "external"}, score=0.95)
    ]

    # Mock SSOT read_register
    with patch("src.context_provider.get_federated_memory_manager", return_value=mock_memory):
        with patch("src.context_provider.read_register") as mock_read:
            mock_read.side_effect = [
                [{"title": "Task 1", "status": "in_progress"}],  # tasks
                [{"id": "LAW-123", "status": "open"}],  # legal_cases
            ]

            provider = GlobalContextProvider()
            context = await provider.get_context("query about LAW-123")

            assert "memory" in context
            assert len(context["memory"]) == 1
            assert context["memory"][0]["content"] == "federated knowledge"

            assert "registers" in context
            assert "active_tasks" in context["registers"]
            assert context["registers"]["matched_case"]["id"] == "LAW-123"

            formatted = provider.format_context_for_prompt(context)
            assert "GLOBAL CONTEXT" in formatted
            assert "Task 1" in formatted
            assert "LAW-123" in formatted


def test_shared_policy_manager_aggregation(mock_policy_settings, tmp_path):
    local_repo = tmp_path / "local"
    external_repo = tmp_path / "external"
    local_repo.mkdir()
    external_repo.mkdir()

    local_policy = {"cost_limits": {"max_tokens_per_run": 5000}, "security_scopes": ["local_repo"]}
    external_policy = {"cost_limits": {"max_tokens_per_run": 3000}, "security_scopes": ["external_repo"]}

    import json

    with open(local_repo / "governance_policy.json", "w") as f:
        json.dump(local_policy, f)
    with open(external_repo / "governance_policy.json", "w") as f:
        json.dump(external_policy, f)

    mock_policy_settings.repo_root = local_repo
    mock_policy_settings.federated_repos = [external_repo]

    manager = SharedPolicyManager()
    manager.local_policy_path = local_repo / "governance_policy.json"
    manager.load_policies()

    aggregated = manager.get_aggregated_policy()

    # Cost limit should be the minimum (3000)
    assert aggregated["cost_limits"]["max_tokens_per_run"] == 3000
    # Security scopes should be merged
    assert "local_repo" in aggregated["security_scopes"]
    assert "external_repo" in aggregated["security_scopes"]

    # Check compliance
    ok, msg = manager.check_compliance("token_usage", {"tokens": 2000})
    assert ok is True

    fail, msg = manager.check_compliance("token_usage", {"tokens": 4000})
    assert fail is False
    assert "exceeds shared policy limit" in msg
