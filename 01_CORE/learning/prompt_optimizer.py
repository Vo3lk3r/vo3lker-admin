from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class PromptVersion:
  agent_id: str
  prompt: str
  quality_score: float
  version: int
  updated_at: str = field(default_factory=_utc_now_iso)


class PromptOptimizer:
  def optimize_prompts(self, agent_id: str, base_prompt: str, performance_score: float, feedback_comment: str = "") -> PromptVersion:
    if not agent_id.strip() or not base_prompt.strip():
      raise ValueError("agent_id and base_prompt are required.")
    hint = "Focus on precision and explicit validation."
    if feedback_comment:
      hint = f"Address feedback: {feedback_comment[:120]}"
    optimized = f"{base_prompt.strip()}\n\nOptimization Hint: {hint}"
    version = 2 if performance_score < 0.8 else 1
    return PromptVersion(
      agent_id=agent_id,
      prompt=optimized,
      quality_score=round(max(0.0, min(1.0, performance_score)), 6),
      version=version,
    )
