"""
Agent module - Unified agent interfaces and orchestration.

This module provides the foundation for multi-agent workflows in vo3lkr.
"""

from src.agents.base import Agent, AgentConfig, AgentResult
from src.agents.implementations import (
    ContentProducerAgent,
    DevOpsEngineerAgent,
    FinanceControllerAgent,
    FunnelBuilderAgent,
    GeneralistAgent,
    LegalNavigatorAgent,
)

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
]
