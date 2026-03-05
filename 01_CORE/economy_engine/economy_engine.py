from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from capital_flywheel import CapitalFlywheel
from cost_analyzer import CostAnalyzer
from economic_decision_engine import EconomicDecisionEngine
from investment_engine import InvestmentEngine
from opportunity_scanner import OpportunityScanner
from profit_calculator import ProfitCalculator
from resource_allocator import ResourceAllocator
from revenue_tracker import RevenueTracker
from risk_analyzer import RiskAnalyzer
from roi_analyzer import ROIAnalyzer


class EconomyEngine:
    def __init__(self, log_file: Optional[Union[str, Path]] = None) -> None:
        self.revenue = RevenueTracker()
        self.costs = CostAnalyzer()
        self.profit = ProfitCalculator()
        self.allocator = ResourceAllocator()
        self.investments = InvestmentEngine()
        self.scanner = OpportunityScanner()
        self.roi = ROIAnalyzer()
        self.risk = RiskAnalyzer()
        self.decision = EconomicDecisionEngine()
        self.flywheel = CapitalFlywheel()
        self.logger = self._build_logger(log_file)
        self.metrics = {
            "revenue_entries": 0,
            "cost_entries": 0,
            "investment_proposals": 0,
            "opportunities_detected": 0,
            "decisions_made": 0,
        }

    def track_revenue(self, source: str, amount: float, category: str = "general") -> Dict[str, object]:
        entry = self.revenue.add_revenue(source, amount, category)
        self.metrics["revenue_entries"] += 1
        self.logger.info("Revenue tracked: source=%s amount=%.2f", source, amount)
        return entry

    def track_cost(self, cost_type: str, amount: float, fixed: bool = False) -> Dict[str, object]:
        entry = self.costs.add_cost(cost_type, amount, fixed)
        self.metrics["cost_entries"] += 1
        self.logger.info("Cost tracked: type=%s amount=%.2f", cost_type, amount)
        return entry

    def calculate_profit(self) -> Dict[str, float]:
        total_revenue = self.revenue.total_revenue()
        total_cost = self.costs.total_cost()
        value = self.profit.calculate_profit(total_revenue, total_cost)
        margin = self.profit.profit_margin(total_revenue, value)
        return {
            "revenue": total_revenue,
            "cost": total_cost,
            "profit": value,
            "margin": margin,
        }

    def analyze_roi(self, capital: float, return_value: float) -> Dict[str, float]:
        roi_value = self.roi.calculate_roi(capital, return_value)
        return {
            "capital": float(capital),
            "return_value": float(return_value),
            "roi": roi_value,
        }

    def allocate_resources(self, budget: float, priorities: Dict[str, float]) -> Dict[str, float]:
        allocation = self.allocator.allocate(budget, priorities)
        self.logger.info("Resources allocated for budget=%.2f", budget)
        return allocation

    def detect_opportunities(self, market_signals: List[Dict[str, object]]) -> List[Dict[str, object]]:
        opportunities = self.scanner.scan(market_signals)
        self.metrics["opportunities_detected"] += len(opportunities)
        self.logger.info("Detected %s opportunities.", len(opportunities))
        return opportunities

    def optimize_investments(self, proposals: List[Dict[str, object]], max_risk: float = 0.7) -> Dict[str, Any]:
        for item in proposals:
            self.investments.propose(
                name=str(item.get("name", "unnamed")),
                capital=float(item.get("capital", 0.0)),
                expected_return=float(item.get("expected_return", 0.0)),
                risk_score=float(item.get("risk_score", 1.0)),
            )
            self.metrics["investment_proposals"] += 1

        selected = self.decision.select_investments(self.investments.proposals(), max_risk=max_risk)
        selected_roi = [
            self.roi.calculate_roi(float(item["capital"]), float(item["expected_return"]))
            for item in selected
        ]
        avg_roi = sum(selected_roi) / len(selected_roi) if selected_roi else 0.0
        risk_profiles = {str(item["name"]): self.risk.analyze(item) for item in selected}
        self.metrics["decisions_made"] += 1
        self.logger.info("Investment optimization complete. selected=%s", len(selected))
        return {
            "selected": selected,
            "average_roi": avg_roi,
            "risk_profiles": risk_profiles,
        }

    def economic_decision(self, current_capital: float, reinvest_ratio: float = 0.5) -> Dict[str, Any]:
        summary = self.calculate_profit()
        flywheel_projection = self.flywheel.project_next_capital(
            current_capital=float(current_capital),
            reinvest_ratio=float(reinvest_ratio),
            realized_profit=float(summary["profit"]),
        )
        expand = self.decision.should_expand(
            profit_margin=float(summary["margin"]),
            average_roi=0.2 if summary["profit"] > 0 else 0.0,
        )
        self.metrics["decisions_made"] += 1
        return {
            "profit_summary": summary,
            "flywheel": flywheel_projection,
            "expand_recommendation": expand,
            "metrics": dict(self.metrics),
        }

    def monitor(self) -> Dict[str, Any]:
        return {
            "metrics": dict(self.metrics),
            "totals": {
                "revenue": self.revenue.total_revenue(),
                "cost": self.costs.total_cost(),
            },
        }

    @staticmethod
    def _build_logger(log_file: Optional[Union[str, Path]]) -> logging.Logger:
        target = Path(log_file) if log_file else Path(__file__).with_name("economy.log")
        target.parent.mkdir(parents=True, exist_ok=True)
        logger = logging.getLogger("vo3lkr.economy")
        logger.setLevel(logging.INFO)
        if not any(
            isinstance(handler, logging.FileHandler) and Path(handler.baseFilename) == target
            for handler in logger.handlers
        ):
            handler = logging.FileHandler(target, encoding="utf-8")
            formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        logger.propagate = False
        return logger
