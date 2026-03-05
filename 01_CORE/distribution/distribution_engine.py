from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

from channel_manager import manage_channels
from content_repurposer import repurpose_content
from cross_posting import cross_post_content
from distribution_analytics import analyze_distribution_performance
from scheduler import schedule_publishing
from seo_publisher import optimize_seo_metadata
from social_amplifier import amplify_social_reach
from traffic_router import route_traffic_to_funnels
from upload_automation import automate_content_uploads

BASE_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = BASE_DIR.parent.parent
LOG_PATH = BASE_DIR / "distribution.log"


def _log(message: str) -> None:
  LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
  with LOG_PATH.open("a", encoding="utf-8") as handle:
    handle.write(f"{dt.datetime.now(dt.UTC).isoformat()} {message}\n")


def _sample_content() -> dict:
  return {
    "title": "VO3LK3R AI OS Weekly Update",
    "body": (
      "This update covers autonomous workflows, reliability improvements, "
      "content strategy alignment, and distribution optimization across all channels."
    ),
  }


def _persist(path: Path, payload: dict) -> Path:
  path.parent.mkdir(parents=True, exist_ok=True)
  path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
  return path


def run_distribution_engine() -> dict:
  _log("distribution run started")
  channels_state = manage_channels()
  content = _sample_content()
  repurposed = repurpose_content(content)
  seo = optimize_seo_metadata(content)
  schedule = schedule_publishing(channels_state["channels"])
  uploads = automate_content_uploads(schedule, repurposed, seo)
  cross_posts = cross_post_content(uploads)
  amplification = amplify_social_reach(cross_posts)
  routing = route_traffic_to_funnels(amplification)
  analytics = analyze_distribution_performance(uploads, routing, amplification)

  strategy_feed = _persist(
    WORKSPACE_ROOT / "01_CORE" / "strategy" / "distribution_feed.json",
    {
      "channels": channels_state,
      "schedule": schedule,
      "uploads": uploads,
      "cross_posts": cross_posts,
      "amplification": amplification,
      "routing": routing,
      "analytics": analytics,
    },
  )
  _persist(BASE_DIR / "data" / "latest_distribution_run.json", analytics)

  result = {
    "channels": channels_state,
    "seo": seo,
    "schedule": schedule,
    "uploads": uploads,
    "cross_posts": cross_posts,
    "amplification": amplification,
    "routing": routing,
    "analytics": analytics,
    "strategy_feed": str(strategy_feed),
  }
  _log(
    "distribution run completed "
    f"queued={uploads['queued_uploads']} "
    f"boost={amplification['amplification_actions']} "
    f"throughput={analytics['throughput_score']}"
  )
  return result


def _build_parser() -> argparse.ArgumentParser:
  parser = argparse.ArgumentParser(description="VO3LK3R Distribution Engine")
  parser.add_argument("--json", action="store_true", help="Print JSON output")
  return parser


def main() -> None:
  args = _build_parser().parse_args()
  result = run_distribution_engine()
  if args.json:
    print(json.dumps(result, indent=2))
    return
  print("status: ok")
  print(f"channels: {result['channels']['active_count']}")
  print(f"queued_uploads: {result['uploads']['queued_uploads']}")
  print(f"throughput: {result['analytics']['throughput_score']}")
  print(f"strategy_feed: {result['strategy_feed']}")
  print(f"log: {LOG_PATH}")


if __name__ == "__main__":
  main()
