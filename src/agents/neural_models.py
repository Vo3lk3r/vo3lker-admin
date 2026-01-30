from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class EvolutionStatus(Enum):
    STABLE = "stable"
    OPTIMIZING = "optimizing"
    EVOLVING = "evolving"
    TRANSFORMED = "transformed"


@dataclass
class NeuralOptimizationProposal:
    id: str
    target_swarm: str
    issue_detected: str
    proposed_change: str
    confidence_score: float
    status: str = "pending"  # pending, applied, rejected
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class NeuralArchitectureState:
    generation: int
    active_proposals: list[NeuralOptimizationProposal] = field(default_factory=list)
    global_intelligence_score: float = 0.0
    evolution_history: list[str] = field(default_factory=list)
    last_update: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class SynthesisDNA:
    """
    Phase 104: Template DNA for Neural Synthesis.
    Defines modular fragments used to reconstruct hybrid agents.
    """

    id: str
    base_class: str
    mandatory_imports: list[str]
    logic_snippets: list[str]
    governance_hooks: list[str]
    resonance_bias: str = "neutral"

    def assemble(self) -> str:
        imports = "\n".join(self.mandatory_imports)
        snippets = "\n\n".join(self.logic_snippets)
        hooks = "\n".join([f"    await self.governance.{h}()" for h in self.governance_hooks])

        return f"""
{imports}

class SynthesizedAgent({self.base_class}):
    \"\"\"Synthesized via Neural Template DNA v1.0\"\"\"

    async def run_workflow(self, task, context):
        # Hooks
{hooks}

        # Core Logic
{snippets}

        return {{"status": "completed", "result": "DNA-Assembled Output"}}
"""
