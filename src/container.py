"""
AppContainer - Dependency Injection Container for vo3lkr.
Uses dependency-injector for structured singleton management.
"""

import importlib
import logging

from dependency_injector import containers, providers

from src.config import get_settings
from src.governance.black_box import get_black_box
from src.governance.resource_scaler import get_resource_scaler

logger = logging.getLogger(__name__)


class AppContainer(containers.DeclarativeContainer):
    """
    Main dependency container for the application.
    """

    config = providers.Configuration()

    # Core system settings
    settings = providers.Singleton(get_settings)

    # Agents & Markets
    auction_engine = providers.Singleton("src.agents.auction_engine.get_auction_engine")
    nas_manager = providers.Singleton("src.agents.nas_manager.get_nas_manager")

    # Security & Governance
    black_box = providers.Singleton(get_black_box)
    resource_scaler = providers.Singleton(get_resource_scaler)
    adversarial_guard = providers.Singleton("src.governance.adversarial_guard.get_adversarial_guard")
    resonance_engine = providers.Singleton("src.governance.emotional_resonance.get_resonance_engine")
    budget_auditor = providers.Singleton("src.governance.budget_auditor.get_budget_auditor")
    co_consciousness_engine = providers.Singleton("src.governance.co_consciousness.get_co_consciousness_engine")
    compliance_guardrails = providers.Singleton("src.governance.compliance.get_compliance_guardrails")
    conflict_resolver = providers.Singleton("src.governance.conflict_resolver.get_conflict_resolver")
    efficiency_monitor = providers.Singleton("src.governance.efficiency.get_efficiency_monitor")
    eval_mesh = providers.Singleton("src.governance.eval_mesh.get_eval_mesh")
    omega_interlock = providers.Singleton("src.governance.omega_interlock.get_omega_interlock")
    persona_optimizer = providers.Singleton("src.governance.persona_optimizer.get_persona_optimizer")
    policy_manager = providers.Singleton("src.governance.policy_manager.get_policy_manager")
    predictive_debugger = providers.Singleton("src.governance.predictive_debugger.get_predictive_debugger")
    reputation_system = providers.Singleton("src.governance.reputation.get_reputation_system")
    arbitrage_engine = providers.Singleton("src.governance.resource_arbitrage.get_arbitrage_engine")
    alignment_monitor = providers.Singleton("src.governance.singularity.get_alignment_monitor")
    verifier = providers.Singleton("src.governance.verification_agent.get_verification_agent")

    # Execution Engines
    speculative_engine = providers.Singleton("src.speculative_engine.get_speculative_engine")
    sovereignty_engine = providers.Singleton("src.sovereignty_engine.get_sovereignty_engine")
    discovery_engine = providers.Singleton("src.agents.service_discovery.get_discovery_engine")
    purpose_engine = providers.Singleton("src.purpose_engine.get_purpose_engine")

    # Tools & Skills
    tool_manager = providers.Singleton("src.agents.autonomous_tool_manager.get_autonomous_tool_manager")
    skill_engine = providers.Singleton("src.agents.skill_acquisition.get_skill_acquisition_engine")
    hot_swap_engine = providers.Singleton("src.agents.hot_swap_engine.get_hot_swap_engine")
    doc_synthesizer = providers.Singleton("src.agents.doc_synthesis.get_doc_synthesis_engine")

    # Memory
    memory_compressor = providers.Singleton("src.memory.compressor.get_memory_compressor")
    holographic_memory = providers.Singleton("src.memory.holographic_index.get_holographic_memory")
    knowledge_graph = providers.Singleton("src.memory.knowledge_graph.get_knowledge_graph")
    prefetcher = providers.Singleton("src.memory.prefetcher.get_context_prefetcher")

    # Meta
    meta_synthesizer = providers.Singleton("src.meta_intelligence.get_meta_synthesizer")
    visualizer = providers.Singleton("src.utils.visualizer.get_visualizer")
    cross_repo_analyzer = providers.Singleton("src.utils.cross_repo_analyzer.get_cross_repo_analyzer")

    # State Management
    shared_state = providers.Singleton("src.shared_state.get_shared_state_manager")

    # Orchestrator
    orchestrator = providers.Singleton(
        "src.agent_orchestrator.AgentOrchestrator",
        discovery_engine=discovery_engine,
        sovereignty_engine=sovereignty_engine,
        speculative_engine=speculative_engine,
        purpose_engine=purpose_engine,
    )


def initialize_vo3lkr() -> AppContainer:
    """
    Initializes the container and wires all core modules.
    """
    container = AppContainer()
    # Limit wiring to modules that actually use Provide/@inject to avoid
    # importing the entire src package (which can be expensive).
    module_names = ["src.agent_orchestrator", "src.shared_state"]
    modules = []
    for module_name in module_names:
        try:
            modules.append(importlib.import_module(module_name))
        except Exception as exc:
            logger.warning("container_wire_module_import_failed module=%s error=%s", module_name, exc)
    if modules:
        container.wire(modules=modules)
    else:
        logger.warning("container_wire_skipped_no_modules")
    return container
