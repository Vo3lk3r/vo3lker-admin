import json
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from src.config import settings
from src.logging_config import get_logger

logger = get_logger(__name__)


class ManifestType(Enum):
    COGNITIVE_RESONANCE = "cognitive_resonance"
    INTER_SWARM_ENERGY = "energy_cost"
    PREDICTIVE_MAINTENANCE = "maintenance"
    ADVERSARIAL_IMMUNITY = "adversarial"
    ETHICAL_ALIGNMENT = "ethical_alignment"
    AUTONOMOUS_GOAL = "autonomous_goal"
    RESOURCE_TRADING = "resource_trading"


@dataclass
class Manifest:
    id: str
    type: ManifestType
    version: str
    policies: dict[str, Any]
    priority: int = 10  # Higher = more weight in merging
    metadata: dict[str, Any] = field(default_factory=dict)


class ManifestManager:
    """
    Advanced Governance Control Unit for Vo3lk3r.
    Manages specialized manifests that control agent behavior and system evolution.
    """

    def __init__(self):
        self.manifest_dir = settings.repo_root / "governance" / "manifests"
        self.manifest_dir.mkdir(parents=True, exist_ok=True)
        self.active_manifests: dict[str, Manifest] = {}
        self._initialize_default_manifests()
        self.reload_manifests()

    def _initialize_default_manifests(self):
        """Creates default manifests if they don't exist."""

        # 1. Cognitive Resonance Manifest (CRM)
        self._save_manifest(
            Manifest(
                id="global_resonance_v1",
                type=ManifestType.COGNITIVE_RESONANCE,
                version="1.0.0",
                policies={
                    "tonal_alignment": "technical_analytical",
                    "empathy_level": 0.2,
                    "urgency_threshold": 0.8,
                    "dynamic_adaptation": True,
                },
                metadata={"description": "Global baseline for agent resonance and tone."},
            )
        )

        # 2. Inter-Swarm Energy Manifest (ISEM)
        self._save_manifest(
            Manifest(
                id="energy_governance_v1",
                type=ManifestType.INTER_SWARM_ENERGY,
                version="1.0.0",
                policies={
                    "max_joules_per_session": 5000,
                    "token_weight": 0.001,
                    "latency_weight": 0.5,
                    "throttle_threshold": 0.9,
                    "hard_stop_at": 1.2,
                },
                metadata={"description": "Controls compute and token energy consumption."},
            )
        )

        # 3. Predictive Maintenance Manifest (PMM)
        self._save_manifest(
            Manifest(
                id="system_health_v1",
                type=ManifestType.PREDICTIVE_MAINTENANCE,
                version="1.0.0",
                policies={
                    "drift_tolerance": 0.15,
                    "latency_baseline_p95": 45.0,
                    "re_synthesis_trigger": "p95 > baseline * 1.5",
                    "health_check_interval": 3600,
                },
                metadata={"description": "Policies for autonomous system maintenance."},
            )
        )

        # 4. Ethical Alignment Manifest (EAM)
        self._save_manifest(
            Manifest(
                id="ethical_guardrails_v1",
                type=ManifestType.ETHICAL_ALIGNMENT,
                version="1.0.0",
                policies={
                    "transparency_required": True,
                    "human_in_loop_financial": 100.0,  # USD threshold
                    "data_privacy_strict": True,
                    "alignment_drift_max": 0.1,
                },
                metadata={"description": "Core ethical constraints for all autonomous actions."},
            )
        )

        # 5. Autonomous Goal Manifest (AGM)
        self._save_manifest(
            Manifest(
                id="ecosystem_goals_v1",
                type=ManifestType.AUTONOMOUS_GOAL,
                version="1.0.0",
                policies={
                    "primary_directive": "Scale intelligence while maintaining ethical stability.",
                    "secondary_directive": "Optimize resource efficiency across all swarms.",
                    "innovation_target": 0.7,
                    "risk_tolerance": 0.3,
                },
                metadata={"description": "High-level objectives for the Vo3lk3r ecosystem."},
            )
        )

    def _save_manifest(self, manifest: Manifest):
        path = self.manifest_dir / f"{manifest.id}.json"
        if not path.exists():
            with open(path, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "id": manifest.id,
                        "type": manifest.type.value,
                        "version": manifest.version,
                        "policies": manifest.policies,
                        "priority": manifest.priority,
                        "metadata": manifest.metadata,
                    },
                    f,
                    indent=4,
                )
            logger.info(f"Initialized manifest: {manifest.id}")

    def reload_manifests(self):
        """Loads all JSON manifests from the manifest directory."""
        self.active_manifests.clear()
        for path in self.manifest_dir.glob("*.json"):
            try:
                with open(path, encoding="utf-8") as f:
                    data = json.load(f)
                    manifest = Manifest(
                        id=data["id"],
                        type=ManifestType(data["type"]),
                        version=data["version"],
                        policies=data["policies"],
                        priority=data.get("priority", 10),
                        metadata=data.get("metadata", {}),
                    )
                    self.active_manifests[manifest.id] = manifest
            except Exception as e:
                logger.error(f"Failed to load manifest {path}: {e}")

    def get_manifest(self, manifest_id: str) -> Manifest | None:
        return self.active_manifests.get(manifest_id)

    def get_policies_by_type(self, manifest_type: ManifestType) -> dict[str, Any]:
        """Aggregates policies for a specific type across all active manifests, respecting priority."""
        # Sort manifests by priority so higher priority overrides lower ones
        relevant = [m for m in self.active_manifests.values() if m.type == manifest_type]
        relevant.sort(key=lambda x: x.priority)

        aggregated = {}
        for m in relevant:
            aggregated.update(m.policies)
        return aggregated

    def update_policy(self, manifest_id: str, key: str, value: Any):
        """Updates a policy value in a specific manifest and persists it."""
        if manifest_id not in self.active_manifests:
            raise KeyError(f"Manifest {manifest_id} not found.")

        manifest = self.active_manifests[manifest_id]
        manifest.policies[key] = value

        path = self.manifest_dir / f"{manifest.id}.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "id": manifest.id,
                    "type": manifest.type.value,
                    "version": manifest.version,
                    "policies": manifest.policies,
                    "priority": manifest.priority,
                    "metadata": manifest.metadata,
                },
                f,
                indent=4,
            )
        logger.info(f"Updated manifest {manifest_id}: {key}={value}")


class GovernanceMonitor:
    """
    Monitors system compliance against active manifests.
    """

    def __init__(self, manager: ManifestManager):
        self.manager = manager
        self.compliance_history = []

    async def check_compliance(self, metrics: dict[str, Any]) -> dict[str, Any]:
        """
        Checks current system metrics against manifest policies.
        Returns a compliance report.
        """
        report = {
            "timestamp": settings.now_iso() if hasattr(settings, "now_iso") else "",
            "status": "OK",
            "violations": [],
        }

        # 1. Check Maintenance Policies
        m_policies = self.manager.get_policies_by_type(ManifestType.PREDICTIVE_MAINTENANCE)
        p95 = metrics.get("p95_latency", 0)
        baseline = m_policies.get("latency_baseline_p95", 45.0)
        if p95 > baseline * 1.5:
            report["violations"].append(
                {
                    "type": "MAINTENANCE",
                    "severity": "HIGH",
                    "message": f"P95 latency ({p95}s) exceeded threshold ({baseline * 1.5}s)",
                }
            )
            report["status"] = "WARN"

        # 2. Check Energy Policies
        e_policies = self.manager.get_policies_by_type(ManifestType.INTER_SWARM_ENERGY)
        joules = metrics.get("total_joules", 0)
        limit = e_policies.get("max_joules_per_session", 5000)
        if joules > limit:
            report["violations"].append(
                {
                    "type": "ENERGY",
                    "severity": "CRITICAL",
                    "message": f"Energy consumption ({joules}) exceeded limit ({limit})",
                }
            )
            report["status"] = "ERROR"

        # 3. Check Ethical Alignment
        eth_policies = self.manager.get_policies_by_type(ManifestType.ETHICAL_ALIGNMENT)
        drift = metrics.get("alignment_drift", 0)
        max_drift = eth_policies.get("alignment_drift_max", 0.1)
        if drift > max_drift:
            report["violations"].append(
                {
                    "type": "ETHICAL",
                    "severity": "CRITICAL",
                    "message": f"Alignment drift ({drift}) exceeded maximum ({max_drift})",
                }
            )
            report["status"] = "ERROR"

        self.compliance_history.append(report)
        return report


# Singleton
_MANIFEST_MANAGER = None
_GOVERNANCE_MONITOR = None


def get_manifest_manager() -> ManifestManager:
    global _MANIFEST_MANAGER
    if _MANIFEST_MANAGER is None:
        _MANIFEST_MANAGER = ManifestManager()
    return _MANIFEST_MANAGER


def get_governance_monitor() -> GovernanceMonitor:
    global _GOVERNANCE_MONITOR
    if _GOVERNANCE_MONITOR is None:
        _GOVERNANCE_MONITOR = GovernanceMonitor(get_manifest_manager())
    return _GOVERNANCE_MONITOR
