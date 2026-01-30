import uuid

import structlog

from src.agents.neural_models import NeuralArchitectureState, NeuralOptimizationProposal
from src.agents.sla_governance import get_sla_engine
from src.config import settings
from src.memory.manager import get_memory_manager
from src.shared_state import get_shared_state_manager

logger = structlog.get_logger(__name__)


class NeuralEvolutionEngine:
    """
    Phase 96: Neural Synthesis & Evolutionary Architecture.
    Analyzes system performance and proposes structural optimizations.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self.repo_name = settings.repo_root.name
        self.memory = get_memory_manager()
        self.state = get_shared_state_manager()
        self.sla = get_sla_engine()
        self._initialized = True
        logger.info(f"NeuralEvolutionEngine (Phase 96) initialized for {self.repo_name}.")

    async def get_state(self) -> NeuralArchitectureState:
        """Retrieves current neural architecture state."""
        data = self.state.get("neural:architecture:state")
        if not data:
            # Initialize default state
            state = NeuralArchitectureState(generation=1, active_proposals=[], global_intelligence_score=0.85)
            await self._save_state(state)
            return state

        return self._deserialize_state(data)

    async def analyze_and_evolve(self):
        """Analyzes recent performance and potentially proposes evolutions."""
        state = await self.get_state()

        # 1. Search for recent items in memory (empty query returns latest)
        recent_items = self.memory.search("", limit=20)

        # Filter for SLA breaches in Python to avoid EF crashes
        breaches = [
            item
            for item in recent_items
            if "SLA BREACH" in item.content or (item.metadata and item.metadata.get("event") == "breach")
        ]

        new_proposals = []
        existing_targets = {p.target_swarm for p in state.active_proposals if p.status == "pending"}

        for breach in breaches:
            # Simple heuristic: if we have a breach, propose a prompt optimization
            metadata = breach.metadata if hasattr(breach, "metadata") else {}
            provider = metadata.get("provider", "unknown")

            if provider in existing_targets or provider == "unknown":
                continue

            breach_type = metadata.get("breaches", "performance issue")

            proposal_id = f"nop_{str(uuid.uuid4())[:8]}"
            proposal = NeuralOptimizationProposal(
                id=proposal_id,
                target_swarm=provider,
                issue_detected=breach_type,
                proposed_change=f"Optimize {provider} system prompt to prioritize {breach_type.split(':')[0]}",
                confidence_score=0.92,
            )
            new_proposals.append(proposal)

            # Log to mesh
            self.memory.add(
                content=f"NEURAL PROPOSAL: {proposal_id} for {provider} due to {breach_type}",
                metadata={
                    "type": "neural_event",
                    "event": "proposal_created",
                    "proposal_id": proposal_id,
                    "target": provider,
                },
            )

        if new_proposals:
            state.active_proposals.extend(new_proposals)
            state.generation += 1
            state.evolution_history.append(f"Gen {state.generation}: Generated {len(new_proposals)} proposals.")
            await self._save_state(state)
            logger.info(f"Phase 96: Neural state evolved to Generation {state.generation}.")

    async def apply_proposal(self, proposal_id: str):
        """Applies a neural optimization proposal."""
        state = await self.get_state()
        for p in state.active_proposals:
            if p.id == proposal_id:
                p.status = "applied"
                state.evolution_history.append(f"Applied optimization {proposal_id} to {p.target_swarm}.")
                await self._save_state(state)

                self.memory.add(
                    content=f"NEURAL OPTIMIZATION APPLIED: {proposal_id} to {p.target_swarm}",
                    metadata={
                        "type": "neural_event",
                        "event": "proposal_applied",
                        "proposal_id": proposal_id,
                        "target": p.target_swarm,
                    },
                )
                return True
        return False

    async def _save_state(self, state: NeuralArchitectureState):
        await self.state.set(
            "neural:architecture:state", self._serialize_state(state), agent_name="NeuralEvolutionEngine"
        )

    def _serialize_state(self, state: NeuralArchitectureState) -> dict:
        return {
            "generation": state.generation,
            "active_proposals": [asdict(p) for p in state.active_proposals],
            "global_intelligence_score": state.global_intelligence_score,
            "evolution_history": state.evolution_history,
            "last_update": state.last_update,
        }

    def _deserialize_state(self, data: dict) -> NeuralArchitectureState:
        proposals = [NeuralOptimizationProposal(**p) for p in data.get("active_proposals", [])]
        return NeuralArchitectureState(
            generation=data["generation"],
            active_proposals=proposals,
            global_intelligence_score=data["global_intelligence_score"],
            evolution_history=data.get("evolution_history", []),
            last_update=data["last_update"],
        )


def asdict(obj):
    from dataclasses import asdict

    return asdict(obj)


def get_neural_engine():
    return NeuralEvolutionEngine()
