from dataclasses import FrozenInstanceError

import pytest

from src.governance.manifests import GovernanceMonitor, ManifestManager


# Fixtures
@pytest.fixture
def mock_settings():
    class MockSettings:
        repo_root = "mock_repo_root"
        now_iso = "2023-02-20T14:30:00"

    return MockSettings()


@pytest.fixture
def mock_manifest_manager(mock_settings):
    manager = ManifestManager()
    manager.manifest_dir = "mock_manifest_dir"
    return manager


@pytest.fixture
def mock_governance_monitor(mock_manifest_manager):
    monitor = GovernanceMonitor(mock_manifest_manager)
    return monitor


# Test functions
def test_manifest_manager_init(mock_manifest_manager):
    assert isinstance(mock_manifest_manager, ManifestManager)


def test_manifest_manager_reload_manifests(mock_manifest_manager, caplog):
    # Mock reload manifests
    mock_manifests = [
        {"id": "global_resonance_v1", "type": "cognitive_resonance", "version": "1.0.0"},
        {"id": "energy_governance_v1", "type": "inter_swarm_energy", "version": "1.0.0"},
    ]
    mock_manifest_manager.active_manifests = {}
    with pytest.raises(FrozenInstanceError):
        mock_manifest_manager.reload_manifests()

    # Check if logger was called
    assert "Failed to load manifest" in caplog.text


def test_governance_monitor_check_compliance(mock_governance_monitor, caplog):
    metrics = {"p95_latency": 60.0}
    report = mock_governance_monitor.check_compliance(metrics)

    # Check if logger was called
    assert "violations" in report

    # Check compliance history
    assert len(mock_governance_monitor.compliance_history) == 1


def test_manifest_manager_get_policies_by_type(mock_manifest_manager):
    policies = mock_manifest_manager.get_policies_by_type(ManifestType.PREDICTIVE_MAINTENANCE)

    # Check if policies are correctly aggregated
    assert "latency_baseline_p95" in policies


def test_manifest_manager_update_policy(mock_manifest_manager, caplog):
    manifest_id = "global_resonance_v1"
    key = "tonal_alignment"
    value = "human_analytical"
