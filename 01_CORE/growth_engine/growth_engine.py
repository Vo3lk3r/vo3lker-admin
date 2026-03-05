from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

from audience_builder import build_audiences
from campaign_engine import run_campaigns
from conversion_analyzer import analyze_conversions
from experiment_engine import run_experiments
from funnel_analyzer import optimize_funnels
from growth_analytics import track_growth_metrics
from growth_optimizer import optimize_growth
from monetization_optimizer import optimize_monetization
from retention_engine import improve_retention
from traffic_analyzer import analyze_traffic
from viral_loop_engine import detect_viral_loops

BASE_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = BASE_DIR.parent.parent
LOG_PATH = BASE_DIR / "growth.log"


def _log(message: str) -> None:
  LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
  with LOG_PATH.open("a", encoding="utf-8") as handle:
    handle.write(f"{dt.datetime.now(dt.UTC).isoformat()} {message}\n")


def _sample_growth_data() -> dict:
  return {
    "sessions": 4200,
    "organic_sessions": 2100,
    "paid_sessions": 1400,
    "bounce_rate": 49.5,
    "signups": 250,
    "purchases": 70,
    "referrals": 580,
    "retention_30d": 33.0,
    "arpu": 42.5,
  }


def _persist(path: Path, payload: dict) -> Path:
  path.parent.mkdir(parents=True, exist_ok=True)
  path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
  return path


def run_growth_engine() -> dict:
  _log("growth run started")
  raw = _sample_growth_data()
  traffic = analyze_traffic(raw)
  conversions = analyze_conversions(raw)
  funnel = optimize_funnels(traffic, conversions)
  experiments = run_experiments(funnel)
  viral = detect_viral_loops(raw)
  retention = improve_retention(raw)
  monetization = optimize_monetization(raw, conversions)
  audiences = build_audiences(traffic, conversions)
  campaigns = run_campaigns(audiences, experiments)
  analytics = track_growth_metrics(traffic, conversions, retention, viral, monetization)
  optimizer = optimize_growth(funnel, experiments, retention, monetization, analytics)

  strategy_feed = _persist(
    WORKSPACE_ROOT / "01_CORE" / "strategy" / "growth_feed.json",
    {
      "traffic": traffic,
      "conversions": conversions,
      "funnel": funnel,
      "experiments": experiments,
      "viral": viral,
      "retention": retention,
      "monetization": monetization,
      "audiences": audiences,
      "campaigns": campaigns,
      "analytics": analytics,
      "optimizer": optimizer,
    },
  )
  _persist(BASE_DIR / "data" / "latest_growth_run.json", analytics)

  result = {
    "traffic": traffic,
    "conversions": conversions,
    "funnel": funnel,
    "experiments": experiments,
    "viral": viral,
    "retention": retention,
    "monetization": monetization,
    "audiences": audiences,
    "campaigns": campaigns,
    "analytics": analytics,
    "optimizer": optimizer,
    "strategy_feed": str(strategy_feed),
  }
  _log(
    "growth run completed "
    f"score={analytics['growth_score']} "
    f"priority={optimizer['priority']} "
    f"campaigns={campaigns['count']}"
  )
  return result


def _build_parser() -> argparse.ArgumentParser:
  parser = argparse.ArgumentParser(description="VO3LK3R Growth Engine")
  parser.add_argument("--json", action="store_true", help="Print JSON output")
  return parser


def main() -> None:
  args = _build_parser().parse_args()
  result = run_growth_engine()
  if args.json:
    print(json.dumps(result, indent=2))
    return
  print("status: ok")
  print(f"growth_score: {result['analytics']['growth_score']}")
  print(f"priority: {result['optimizer']['priority']}")
  print(f"campaigns: {result['campaigns']['count']}")
  print(f"strategy_feed: {result['strategy_feed']}")
  print(f"log: {LOG_PATH}")


if __name__ == "__main__":
  main()
