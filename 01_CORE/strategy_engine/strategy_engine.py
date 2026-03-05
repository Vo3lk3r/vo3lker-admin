from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from competitive_intelligence import CompetitiveIntelligence
from experiment_engine import ExperimentEngine
from feedback_loop import FeedbackLoop
from goal_engine import GoalEngine
from opportunity_scanner import OpportunityScanner
from priority_engine import PriorityEngine
from scenario_simulator import ScenarioSimulator
from strategy_optimizer import StrategyOptimizer
from strategy_planner import StrategyPlanner
from strategic_memory import StrategicMemory


class StrategyEngine:
    def __init__(self, log_file: Optional[Union[str, Path]] = None) -> None:
        self.goals = GoalEngine()
        self.opportunities = OpportunityScanner()
        self.simulator = ScenarioSimulator()
        self.priority = PriorityEngine()
        self.intel = CompetitiveIntelligence()
        self.planner = StrategyPlanner()
        self.experiments = ExperimentEngine()
        self.feedback = FeedbackLoop()
        self.optimizer = StrategyOptimizer()
        self.memory = StrategicMemory()
        self.logger = self._build_logger(log_file)
        self.metrics = {
            "goals_defined": 0,
            "opportunities_detected": 0,
            "simulations_run": 0,
            "decisions_made": 0,
            "optimizations": 0,
        }

    def define_goal(self, name: str, metric: str, target: float, deadline: str | None = None) -> Dict[str, object]:
        goal = self.goals.define_goal(name, metric, target, deadline)
        self.metrics["goals_defined"] += 1
        self.memory.store("goal", goal)
        self.logger.info("Goal defined: %s", name)
        return goal

    def detect_opportunities(self, signals: List[Dict[str, object]]) -> List[Dict[str, object]]:
        found = self.opportunities.detect(signals)
        self.metrics["opportunities_detected"] += len(found)
        self.memory.store("opportunities", {"count": len(found), "items": found})
        self.logger.info("Detected opportunities: %s", len(found))
        return found

    def simulate_scenarios(self, projects: List[Dict[str, object]], scenario: str = "base") -> List[Dict[str, object]]:
        result = self.simulator.simulate(projects, scenario=scenario)
        self.metrics["simulations_run"] += 1
        self.memory.store("simulation", {"scenario": scenario, "results": result})
        return result

    def prioritize_projects(self, projects: List[Dict[str, object]]) -> List[Dict[str, object]]:
        ranked = self.priority.prioritize(projects)
        self.memory.store("priorities", {"items": ranked})
        return ranked

    def optimize_strategies(self, plan: Dict[str, object], experiment_hypotheses: List[Dict[str, object]]) -> Dict[str, object]:
        experiment_results = self.experiments.run(experiment_hypotheses)
        feedback = self.feedback.evaluate(experiment_results)
        optimized = self.optimizer.optimize(plan, feedback)
        self.metrics["optimizations"] += 1
        self.memory.store("optimization", {"plan": plan, "feedback": feedback, "optimized": optimized})
        self.logger.info("Strategy optimization completed.")
        return {
            "experiment_results": experiment_results,
            "feedback": feedback,
            "optimized_plan": optimized,
        }

    def make_strategic_decision(
        self,
        projects: List[Dict[str, object]],
        competitor_signals: List[Dict[str, object]],
        experiment_hypotheses: List[Dict[str, object]],
        scenario: str = "base",
    ) -> Dict[str, Any]:
        ranked = self.prioritize_projects(projects)
        simulated = self.simulate_scenarios(ranked, scenario=scenario)
        intel = self.intel.analyze(competitor_signals)
        plan = self.planner.plan(self.goals.list_goals(), ranked)
        optimized = self.optimize_strategies(plan, experiment_hypotheses)
        self.metrics["decisions_made"] += 1
        decision = {
            "priorities": ranked,
            "simulation": simulated,
            "competitive_intelligence": intel,
            "plan": plan,
            "optimized": optimized,
            "recommended_focus": ranked[0]["name"] if ranked else None,
        }
        self.memory.store("decision", decision)
        self.logger.info("Strategic decision generated.")
        return decision

    def monitor(self) -> Dict[str, Any]:
        return {
            "metrics": dict(self.metrics),
            "memory_entries": len(self.memory.recall()),
        }

    @staticmethod
    def _build_logger(log_file: Optional[Union[str, Path]]) -> logging.Logger:
        target = Path(log_file) if log_file else Path(__file__).with_name("strategy.log")
        target.parent.mkdir(parents=True, exist_ok=True)
        logger = logging.getLogger("vo3lkr.strategy")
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
