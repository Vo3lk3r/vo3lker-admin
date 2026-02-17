"""
Agent module - Unified agent interfaces and orchestration.

This module provides the foundation for multi-agent workflows in vo3lkr.
"""

from src.agents.base import Agent, AgentConfig, AgentResult
from src.agents.daily_summary_agent import DailySummaryAgent
from src.agents.dynamic_reconfig import DynamicReconfigAgent
from src.agents.goal_decomposition import GoalDecompositionAgent
from src.agents.growth_agents import AdsManagerAgent, CommunityManagerAgent, RevenueIntelligenceAgent
from src.agents.implementations import (
    AutopilotAgent,
    ComplianceAgent,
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
from src.agents.proactive_optimizer_agent import ProactiveOptimizerAgent
from src.agents.purpose_discovery import PurposeDiscoveryAgent
from src.agents.self_reflection_agent import SelfReflectionAgent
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
    "AutopilotAgent",
    "ComplianceAgent",
    "GoalDecompositionAgent",
    "AdsManagerAgent",
    "CommunityManagerAgent",
    "RevenueIntelligenceAgent",
    "AutonomousToolDiagnosisAgent",
    "DynamicReconfigAgent",
    "PredictiveMaintenanceAgent",
    "PurposeDiscoveryAgent",
    "SelfReflectionAgent",
    "DailySummaryAgent",
    "ProactiveOptimizerAgent",
    "SovereigntyAgent",
    "NeuralSynthesisAgent",
    "MultiSwarmOrchestrator",
    "get_multi_swarm_orchestrator",
]
