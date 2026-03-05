from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class PromptProfile:
  prompt: str
  length: int
  complexity: float
  signals: dict[str, Any] = field(default_factory=dict)


class PromptAnalyzer:
  def analyze_prompt(self, prompt: str) -> PromptProfile:
    text = str(prompt or "")
    if not text.strip():
      raise ValueError("Prompt is required.")
    tokens = text.split()
    length = len(tokens)
    complexity = min(1.0, (length / 200.0) + (0.1 if any(ch in text for ch in [":", "{", "}", "(", ")"]) else 0.0))
    signals = {
      "has_code": any(x in text for x in ["def ", "class ", "function", "```", "import "]),
      "has_math": any(ch.isdigit() for ch in text),
      "requires_reasoning": any(x in text.lower() for x in ["why", "analyze", "compare", "optimize", "design"]),
    }
    return PromptProfile(prompt=text, length=length, complexity=round(complexity, 6), signals=signals)

  def detect_task_type(self, profile: PromptProfile) -> str:
    prompt_l = profile.prompt.lower()
    if profile.signals.get("has_code"):
      return "coding"
    if any(x in prompt_l for x in ["summarize", "rewrite", "translate"]):
      return "language"
    if any(x in prompt_l for x in ["plan", "strategy", "architecture", "design"]):
      return "planning"
    if profile.signals.get("requires_reasoning"):
      return "reasoning"
    return "general"
