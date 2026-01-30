"""
Agent module - Unified agent interfaces and orchestration.

This module provides the foundation for multi-agent workflows in vo3lkr.
"""

from src.agents.base import Agent, AgentConfig, AgentResult
from src.agents.dynamic_reconfig import DynamicReconfigAgent
from src.agents.implementations import (
    ContentProducerAgent,
    DevOpsEngineerAgent,
    FinanceControllerAgent,
    FunnelBuilderAgent,
    GeneralistAgent,
    LegalNavigatorAgent,
)
from src.agents.neural_synthesis import (
    MultiSwarmOrchestrator,
    NeuralSynthesisAgent,
    get_multi_swarm_orchestrator,
)
from src.agents.predictive_maintenance import PredictiveMaintenanceAgent
from src.agents.purpose_discovery import PurposeDiscoveryAgent
from src.agents.sovereignty_agent import SovereigntyAgent
from src.agents.tool_diagnosis import AutonomousToolDiagnosisAgent

__all__ = [
    "Agent",
    "AgentConfig",
    "AgentResult",
    "LegalNavigatorAgent",
    "FinanceControllerAgent",
    "DevOpsEngineerAgent",
    "ContentProducerAgent",
    "FunnelBuilderAgent",
    "GeneralistAgent",
    "AutonomousToolDiagnosisAgent",
    "DynamicReconfigAgent",
    "PredictiveMaintenanceAgent",
    "PurposeDiscoveryAgent",
    "SovereigntyAgent",
    "NeuralSynthesisAgent",
    "MultiSwarmOrchestrator",
    "get_multi_swarm_orchestrator",
]
