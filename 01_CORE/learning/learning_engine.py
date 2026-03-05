from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from experience_memory import ExperienceMemory
from feedback_collector import FeedbackCollector
from performance_analyzer import PerformanceAnalyzer
from prompt_optimizer import PromptOptimizer
from reward_engine import RewardEngine
from strategy_updater import StrategyUpdater


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


class LearningEngine:
  def __init__(self, root: str | Path) -> None:
    self.root = Path(root).resolve()
    base = self.root / "01_CORE" / "learning"
    self.log_path = base / "learning.log"
    self.feedback_collector = FeedbackCollector()
    self.performance_analyzer = PerformanceAnalyzer()
    self.reward_engine = RewardEngine()
    self.strategy_updater = StrategyUpdater()
    self.prompt_optimizer = PromptOptimizer()
    self.experience_memory = ExperienceMemory(base / "experience_memory.json")

  def train_agent_skills(
    self,
    task_id: str,
    agent_id: str,
    task_result: dict[str, Any],
    feedback_rating: float,
    feedback_comment: str = "",
    base_prompt: str = "Execute task with safe defaults.",
  ) -> dict[str, Any]:
    feedback = self.feedback_collector.collect_feedback(
      task_id=task_id,
      agent_id=agent_id,
      rating=feedback_rating,
      comment=feedback_comment,
      signals={"task_result_keys": sorted(task_result.keys())},
    )
    report = self.performance_analyzer.analyze_task_results(task_id, agent_id, task_result)
    reward = self.reward_engine.calculate_reward_score(report, feedback_rating=feedback.rating)
    strategy = self.strategy_updater.update_strategies(
      agent_id=agent_id,
      signal_score=report.overall_score,
      adjustments={"last_reward_units": reward.reward_units},
    )
    prompt = self.prompt_optimizer.optimize_prompts(
      agent_id=agent_id,
      base_prompt=base_prompt,
      performance_score=report.overall_score,
      feedback_comment=feedback.comment,
    )
    outcome = "success" if report.overall_score >= 0.6 else "improve"
    experience = self.experience_memory.store_experience(
      task_id=task_id,
      agent_id=agent_id,
      outcome=outcome,
      reward_units=reward.reward_units,
      notes=feedback.comment,
      metadata={"overall_score": report.overall_score, "prompt_version": prompt.version},
    )

    payload = {
      "feedback": asdict(feedback),
      "performance": asdict(report),
      "reward": asdict(reward),
      "strategy": asdict(strategy),
      "prompt": asdict(prompt),
      "experience": asdict(experience),
    }
    self._log("train_agent_skills", {"task_id": task_id, "agent_id": agent_id, "reward_units": reward.reward_units})
    return payload

  def _log(self, event: str, payload: dict[str, Any]) -> None:
    self.log_path.parent.mkdir(parents=True, exist_ok=True)
    self.log_path.touch(exist_ok=True)
    with self.log_path.open("a", encoding="utf-8") as fp:
      fp.write(json.dumps({"time": _utc_now_iso(), "event": event, "payload": payload}, ensure_ascii=True) + "\n")


def main() -> int:
  root = Path(__file__).resolve().parents[2]
  engine = LearningEngine(root)
  result = engine.train_agent_skills(
    task_id="task-learning-demo",
    agent_id="agent-alpha",
    task_result={"ok": True, "latency_ms": 320, "quality": 0.84},
    feedback_rating=0.9,
    feedback_comment="Good output, keep concise and deterministic.",
    base_prompt="Solve tasks with strong validation.",
  )
  print(result["reward"]["reward_units"])
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
