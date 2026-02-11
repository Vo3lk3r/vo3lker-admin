from __future__ import annotations

from src.agents.neural_models import SynthesisDNA


def test_synthesis_dna_assemble_with_complete_inputs():
    dna = SynthesisDNA(
        id="dna-1",
        base_class="BaseAgent",
        mandatory_imports=["import os", "import json"],
        logic_snippets=["x = 1", "y = x + 1"],
        governance_hooks=["check_alignment", "check_budget"],
    )
    code = dna.assemble()
    assert "class SynthesizedAgent(BaseAgent):" in code
    assert "await self.governance.check_alignment()" in code
    assert "await self.governance.check_budget()" in code
    assert "x = 1" in code
    assert "y = x + 1" in code


def test_synthesis_dna_assemble_handles_missing_or_invalid_lists():
    dna = SynthesisDNA(
        id="dna-2",
        base_class="",
        mandatory_imports=None,  # type: ignore[arg-type]
        logic_snippets=None,  # type: ignore[arg-type]
        governance_hooks=None,  # type: ignore[arg-type]
    )
    code = dna.assemble()
    assert "class SynthesizedAgent(object):" in code
    assert "# Hooks" in code
    assert "pass" in code


def test_synthesis_dna_assemble_filters_empty_entries():
    dna = SynthesisDNA(
        id="dna-3",
        base_class="AgentBase",
        mandatory_imports=["import os", "  ", ""],
        logic_snippets=["", "   ", "result = 42"],
        governance_hooks=["", "  ", "validate"],
    )
    code = dna.assemble()
    assert "import os" in code
    assert "await self.governance.validate()" in code
    assert "result = 42" in code
