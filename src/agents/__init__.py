"""
Agent module - Unified agent interfaces and orchestration.

This module provides the foundation for multi-agent workflows in vo3lkr.
"""

from src.agents.base import Agent, AgentConfig, AgentResult

__all__ = [
    "Agent",
    "AgentConfig",
    "AgentResult",
]
