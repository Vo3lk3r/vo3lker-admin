from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

from content_intelligence import create_content_strategies
from data_flywheel import run_feedback_loops
from distribution_engine import automate_distribution
from economy_engine import analyze_profits
from growth_engine import optimize_growth
from market_intelligence import analyze_markets
from meta_governor import govern_company
from revenue_engine import generate_revenue_streams
from strategy_engine import improve_strategies_automatically
from vision_engine import generate_business_ideas

BASE_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = BASE_DIR.parent.parent
LOG_PATH = BASE_DIR / "company.log"


def _log(message: str) -> None:
  LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
  with LOG_PATH.open("a", encoding="utf-8") as handle:
    handle.write(f"{dt.datetime.now(dt.UTC).isoformat()} {message}\n")


def _persist(path: Path, payload: dict) -> Path:
  path.parent.mkdir(parents=True, exist_ok=True)
  path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
  return path


def run_ai_company_architecture() -> dict:
  _log("ai company cycle started")
  vision = generate_business_ideas()
  market = analyze_markets(WORKSPACE_ROOT)
  content = create_content_strategies(WORKSPACE_ROOT)
  distribution = automate_distribution(WORKSPACE_ROOT)
  growth = optimize_growth(WORKSPACE_ROOT)
  revenue = generate_revenue_streams(WORKSPACE_ROOT)
  economy = analyze_profits(revenue, growth)
  flywheel = run_feedback_loops(WORKSPACE_ROOT)
  strategy = improve_strategies_automatically(vision, market, growth, revenue)
  governor = govern_company(strategy, economy, flywheel)

  payload = {
    "vision": vision,
    "market": market,
    "content": content,
    "distribution": distribution,
    "growth": growth,
    "revenue": revenue,
    "economy": economy,
    "flywheel": flywheel,
    "strategy": strategy,
    "governor": governor,
    "cycle_timestamp": dt.datetime.now(dt.UTC).isoformat(),
  }

  _persist(BASE_DIR / "data" / "company_state.json", payload)
  strategy_feed = _persist(WORKSPACE_ROOT / "01_CORE" / "strategy" / "ai_company_feed.json", payload)
  _log(
    "ai company cycle completed "
    f"focus={strategy['focus']} "
    f"profit_efficiency={economy['profit_efficiency_percent']} "
    f"approved={governor['approved_next_cycle']}"
  )
  return {**payload, "strategy_feed": str(strategy_feed)}


def _build_parser() -> argparse.ArgumentParser:
  parser = argparse.ArgumentParser(description="VO3LK3R AI Company Core")
  parser.add_argument("--json", action="store_true", help="Print JSON output")
  return parser


def main() -> None:
  args = _build_parser().parse_args()
  result = run_ai_company_architecture()
  if args.json:
    print(json.dumps(result, indent=2))
    return
  print("status: ok")
  print(f"focus: {result['strategy']['focus']}")
  print(f"risk: {result['governor']['risk_level']}")
  print(f"approved_next_cycle: {result['governor']['approved_next_cycle']}")
  print(f"strategy_feed: {result['strategy_feed']}")
  print(f"log: {LOG_PATH}")


if __name__ == "__main__":
  main()
