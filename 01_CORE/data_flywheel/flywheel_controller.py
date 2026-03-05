from __future__ import annotations

from pathlib import Path

from automation_trigger import trigger_automations
from data_cleaner import clean_and_filter_data
from data_collector import collect_system_data, persist_raw_data
from data_indexer import index_data
from insight_engine import detect_patterns
from knowledge_integrator import update_knowledge_network
from model_optimizer import optimize_models
from strategy_feedback import update_strategy


class FlywheelController:
  def __init__(self, workspace_root: Path, base_dir: Path) -> None:
    self.workspace_root = workspace_root
    self.base_dir = base_dir
    self.data_dir = base_dir / "data"

  def run_cycle(self) -> dict:
    raw = collect_system_data(self.workspace_root)
    persist_raw_data(self.data_dir / "raw_data.json", raw)

    cleaned = clean_and_filter_data(raw)
    indexed = index_data(self.data_dir / "index.json", cleaned)
    kn = update_knowledge_network(self.workspace_root, cleaned)
    insights = detect_patterns(cleaned, indexed)
    optimized = optimize_models(self.data_dir / "model_state.json", insights)
    strategy = update_strategy(self.data_dir / "strategy_state.json", insights, optimized)
    automations = trigger_automations(self.data_dir / "automation_actions.json", insights, strategy)

    return {
      "raw": raw,
      "cleaned": cleaned,
      "indexed": {"days": len(indexed.get("by_day", {}))},
      "knowledge_update": kn,
      "insights": insights,
      "optimizer": optimized,
      "strategy": strategy,
      "automations": automations,
    }
