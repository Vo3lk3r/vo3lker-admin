from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from cost_optimizer import CostOptimizer
from failover_manager import FailoverManager
from latency_manager import LatencyManager
from model_registry import ModelRegistry, ModelSpec
from prompt_analyzer import PromptAnalyzer
from quality_evaluator import QualityEvaluator
from response_aggregator import ResponseAggregator
from routing_engine import RoutingEngine


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


class ModelRouter:
  def __init__(self, root: str | Path) -> None:
    self.root = Path(root).resolve()
    self.log_path = self.root / "01_CORE" / "model_router" / "router.log"
    self.registry = ModelRegistry()
    self.analyzer = PromptAnalyzer()
    self.router = RoutingEngine()
    self.cost = CostOptimizer()
    self.latency = LatencyManager()
    self.quality = QualityEvaluator()
    self.failover = FailoverManager()
    self.aggregator = ResponseAggregator()
    self._install_defaults()

  def route(self, prompt: str, max_cost: float | None = None, max_latency_ms: float | None = None) -> dict[str, Any]:
    profile = self.analyzer.analyze_prompt(prompt)
    task_type = self.analyzer.detect_task_type(profile)

    candidates = self.registry.available_models()
    candidates = self.cost.optimize_cost(candidates, max_cost=max_cost)
    candidates = self.latency.prioritize_latency(candidates, max_latency_ms=max_latency_ms)

    selected = self.router.select_model(task_type, candidates)
    responses: list[dict[str, Any]] = []

    try:
      primary_response = self._simulate_model_call(selected, prompt, task_type)
      report = self.quality.evaluate_response(selected.model_id, primary_response, task_type)
      responses.append({"model_id": selected.model_id, "response": primary_response, "quality_score": report.quality_score, "confidence": report.confidence})
    except Exception as exc:
      fail_model = self.failover.handle_failover(selected.model_id, candidates)
      if fail_model is None:
        raise RuntimeError(f"Model call failed and no failover model available: {exc}") from exc
      fail_response = self._simulate_model_call(fail_model, prompt, task_type)
      report = self.quality.evaluate_response(fail_model.model_id, fail_response, task_type)
      responses.append({"model_id": fail_model.model_id, "response": fail_response, "quality_score": report.quality_score, "confidence": report.confidence})

    # Optional second opinion when reasoning/planning
    if task_type in {"planning", "reasoning", "coding"} and len(candidates) > 1:
      backup = next((m for m in candidates if m.model_id != responses[0]["model_id"]), None)
      if backup is not None:
        text = self._simulate_model_call(backup, prompt, task_type)
        report = self.quality.evaluate_response(backup.model_id, text, task_type)
        responses.append({"model_id": backup.model_id, "response": text, "quality_score": report.quality_score, "confidence": report.confidence})

    aggregated = self.aggregator.aggregate_model_outputs(responses)
    payload = {
      "task_type": task_type,
      "selected_model": responses[0]["model_id"] if responses else "",
      "profile": asdict(profile),
      "responses": responses,
      "aggregated": asdict(aggregated),
    }
    self._log("route", {"task_type": task_type, "selected_model": payload["selected_model"], "response_count": len(responses)})
    return payload

  def _simulate_model_call(self, spec: ModelSpec, prompt: str, task_type: str) -> str:
    # Deterministic local stub for router behavior.
    return f"[{spec.model_id}] {task_type} response for prompt length {len(prompt)}"

  def _install_defaults(self) -> None:
    self.registry.register_model(ModelSpec(model_id="model-fast", provider="local", capabilities={"general", "language"}, cost_per_1k_tokens=0.1, avg_latency_ms=250, quality_score=0.72))
    self.registry.register_model(ModelSpec(model_id="model-reason", provider="local", capabilities={"reasoning", "planning", "general"}, cost_per_1k_tokens=0.4, avg_latency_ms=900, quality_score=0.9))
    self.registry.register_model(ModelSpec(model_id="model-code", provider="local", capabilities={"coding", "general"}, cost_per_1k_tokens=0.35, avg_latency_ms=700, quality_score=0.88))

  def _log(self, event: str, payload: dict[str, Any]) -> None:
    self.log_path.parent.mkdir(parents=True, exist_ok=True)
    self.log_path.touch(exist_ok=True)
    with self.log_path.open("a", encoding="utf-8") as fp:
      fp.write(json.dumps({"time": _utc_now_iso(), "event": event, "payload": payload}, ensure_ascii=True) + "\n")


def main() -> int:
  root = Path(__file__).resolve().parents[2]
  router = ModelRouter(root)
  out = router.route("Design an execution plan and optimize cost with fallback strategy.")
  print({"task_type": out["task_type"], "selected_model": out["selected_model"], "count": len(out["responses"])})
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
