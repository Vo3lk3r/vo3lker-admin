from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from budget_manager import BudgetManager
from cost_analyzer import CostAnalyzer
from economic_simulator import EconomicSimulator
from market_scanner import MarketScanner
from opportunity_evaluator import OpportunityEvaluator
from profit_estimator import ProfitEstimator
from resource_allocator import ResourceAllocator
from resource_tracker import ResourceTracker
from roi_engine import ROIEngine


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


class EconomyEngine:
  def __init__(self, root: str | Path) -> None:
    self.root = Path(root).resolve()
    self.log_path = self.root / "01_CORE" / "economy" / "economy.log"
    self.resource_tracker = ResourceTracker()
    self.cost_analyzer = CostAnalyzer()
    self.profit_estimator = ProfitEstimator()
    self.roi_engine = ROIEngine()
    self.resource_allocator = ResourceAllocator()
    self.opportunity_evaluator = OpportunityEvaluator()
    self.market_scanner = MarketScanner()
    self.budget_manager = BudgetManager(total_budget=2000.0)
    self.simulator = EconomicSimulator()

  def optimize_strategy_for_profit(
    self,
    resource_updates: dict[str, Any],
    revenue_inputs: dict[str, float],
    market_signals: dict[str, Any],
  ) -> dict[str, Any]:
    resources = self.resource_tracker.track_system_resources(resource_updates)
    costs = self.cost_analyzer.calculate_costs(resources)
    profit = self.profit_estimator.estimate_profits(revenue_inputs, costs.total_cost)
    roi = self.roi_engine.compute_roi(profit.profit, investment=max(1.0, costs.total_cost), monthly_profit=max(0.0, profit.profit / 12.0))

    market_rows = self.market_scanner.scan_market(market_signals)
    opp_scores = self.opportunity_evaluator.analyze_market_opportunities([asdict(x) for x in market_rows])

    priorities = {
      "core_ops": 0.6,
      "automation": 0.4,
    }
    alloc = self.resource_allocator.allocate_budget(self.budget_manager.state().available_budget, priorities)

    best_opp = opp_scores[0] if opp_scores else None
    reserve_amount = min(alloc.budget_units * 0.5, self.budget_manager.state().available_budget)
    reserved = self.budget_manager.reserve(reserve_amount)

    simulations = self.simulator.simulate_economic_outcomes(base_revenue=profit.revenue, base_cost=costs.total_cost)
    best_sim = max(simulations, key=lambda x: x.projected_profit)

    payload = {
      "resources": asdict(resources),
      "costs": asdict(costs),
      "profit": asdict(profit),
      "roi": asdict(roi),
      "market_opportunities": [asdict(x) for x in market_rows],
      "opportunity_scores": [asdict(x) for x in opp_scores],
      "allocation": asdict(alloc),
      "budget": asdict(self.budget_manager.state()),
      "simulations": [asdict(x) for x in simulations],
      "best_simulation": asdict(best_sim),
      "selected_opportunity": asdict(best_opp) if best_opp else None,
      "budget_reserved": reserved,
    }
    self._log("optimize_strategy_for_profit", {"projected_profit": best_sim.projected_profit, "selected_scenario": best_sim.scenario})
    return payload

  def _log(self, event: str, payload: dict[str, Any]) -> None:
    self.log_path.parent.mkdir(parents=True, exist_ok=True)
    self.log_path.touch(exist_ok=True)
    with self.log_path.open("a", encoding="utf-8") as fp:
      fp.write(json.dumps({"time": _utc_now_iso(), "event": event, "payload": payload}, ensure_ascii=True) + "\n")


def main() -> int:
  root = Path(__file__).resolve().parents[2]
  engine = EconomyEngine(root)
  out = engine.optimize_strategy_for_profit(
    resource_updates={"cpu_hours": 42, "memory_gb_hours": 120, "storage_gb": 80, "api_calls": 9000},
    revenue_inputs={"base_revenue": 1800.0, "growth_revenue": 450.0},
    market_signals={"demand": 0.82, "growth": 0.68, "automation_gap": 0.55},
  )
  print({"profit": out["profit"]["profit"], "best_scenario": out["best_simulation"]["scenario"], "roi": out["roi"]["roi"]})
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
