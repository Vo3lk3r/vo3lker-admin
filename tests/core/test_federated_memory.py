from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.memory.base import MemoryItem
from src.memory.federated_manager import FederatedMemoryManager, get_federated_memory_manager


@pytest.fixture
def temp_external_repo(tmp_path):
    repo_dir = tmp_path / "external_repo"
    db_dir = repo_dir / "data" / "chroma_db"
    db_dir.mkdir(parents=True)
    return repo_dir


def test_federated_memory_initialization(temp_external_repo):
    mock_settings = MagicMock()
    mock_settings.federated_repos = [temp_external_repo]

    with patch("src.memory.federated_manager.settings", mock_settings):
        manager = FederatedMemoryManager()
        assert len(manager.external_managers) == 1
        assert manager.local_manager is not None


def test_federated_memory_search_aggregation():
    # Mock local and external managers
    mock_local = MagicMock()
    mock_local.search.return_value = [MemoryItem(content="local doc", metadata={"source": "local"}, score=0.9)]

    mock_external = MagicMock()
    mock_external.search.return_value = [
        MemoryItem(content="external doc", metadata={"source": "external"}, score=0.95)
    ]

    mock_settings = MagicMock()
    mock_settings.federated_repos = [Path("/fake/path")]

    with patch("src.memory.federated_manager.MemoryManager", side_effect=[mock_local, mock_external]):
        with patch("src.memory.federated_manager.settings", mock_settings):
            # Ensure the path exists check passes
            with patch("pathlib.Path.exists", return_value=True):
                manager = FederatedMemoryManager()
                print(f"Local manager: {manager.local_manager}")
                print(f"External managers: {manager.external_managers}")

                results = manager.search("test query", limit=2)
                print(f"Results: {results}")

                assert len(results) == 2
                # Should be sorted by score (0.95 first)
                assert results[0].content == "external doc"
                assert results[1].content == "local doc"


def test_singleton_federated_manager():
    m1 = get_federated_memory_manager()
    m2 = get_federated_memory_manager()
    assert m1 is m2
