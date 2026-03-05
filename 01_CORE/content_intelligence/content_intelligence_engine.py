from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
from typing import Any

from content_performance import track_performance
from experiment_engine import build_experiment_plan
from format_optimizer import optimize_formats
from hook_intelligence import analyze_hooks
from script_generator import generate_script
from thumbnail_intelligence import generate_thumbnail_concepts
from title_intelligence import generate_title_options
from topic_discovery import detect_topics
from viral_scanner import analyze_viral_content

BASE_DIR = Path(__file__).resolve().parent
LOG_PATH = BASE_DIR / "content_intelligence.log"
OUTPUT_PATH = BASE_DIR / "data" / "content_intelligence_output.json"


def _log(message: str) -> None:
  LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
  with LOG_PATH.open("a", encoding="utf-8") as handle:
    handle.write(f"{dt.datetime.now(dt.UTC).isoformat()} {message}\n")


def _default_dataset() -> list[dict[str, Any]]:
  return [
    {
      "platform": "youtube",
      "title": "I Automated My Entire Morning in 7 Days",
      "hook": "I let an AI run my morning schedule for a week.",
      "script": "Day one was chaos. Day three was measurable. Day seven changed my output.",
      "views": 412000,
      "likes": 26500,
      "comments": 1800,
      "shares": 2900,
      "watch_time_seconds": 74,
      "duration_seconds": 95,
    },
    {
      "platform": "tiktok",
      "title": "3 Prompts That Replaced My Team's Status Meetings",
      "hook": "This killed two hours of weekly meetings instantly.",
      "script": "Prompt one aligns goals. Prompt two finds blockers. Prompt three commits execution.",
      "views": 905000,
      "likes": 62100,
      "comments": 4100,
      "shares": 10200,
      "watch_time_seconds": 21,
      "duration_seconds": 28,
    },
    {
      "platform": "linkedin",
      "title": "The Operator Stack Behind a One-Person AI Company",
      "hook": "A solo founder can now run a multi-function operating system.",
      "script": "Planner. Guard. Executor. Verifier. This stack compounds speed and control.",
      "views": 88000,
      "likes": 4200,
      "comments": 290,
      "shares": 360,
      "watch_time_seconds": 35,
      "duration_seconds": 48,
    },
  ]


class ContentIntelligenceEngine:
  def __init__(self, log_path: Path = LOG_PATH) -> None:
    self.log_path = log_path

  def run(
    self,
    content_items: list[dict[str, Any]] | None = None,
    topic_seed: str = "AI operators",
  ) -> dict[str, Any]:
    items = content_items or _default_dataset()
    _log(f"content_intelligence_start items={len(items)} seed={topic_seed}")

    viral = analyze_viral_content(items)
    topics = detect_topics(items)
    hooks = analyze_hooks(items)
    performance = track_performance(items)
    formats = optimize_formats(items, performance=performance, viral=viral)

    best_topic = topic_seed
    if topics["top_topics"]:
      best_topic = topics["top_topics"][0]["topic"]

    script = generate_script(
      topic=best_topic,
      platform=formats["best_platform"],
      hook_style=hooks["recommended_hook_style"],
    )
    titles = generate_title_options(best_topic, hooks["recommended_hook_style"])
    thumbnails = generate_thumbnail_concepts(best_topic, hooks["recommended_hook_style"])
    experiments = build_experiment_plan(
      best_topic,
      titles=titles,
      thumbnail_concepts=thumbnails,
      format_plan=formats,
    )

    result = {
      "status": "ok",
      "generated_at_utc": dt.datetime.now(dt.UTC).isoformat(),
      "scanned_items": len(items),
      "viral_analysis": viral,
      "topic_discovery": topics,
      "hook_intelligence": hooks,
      "performance_tracking": performance,
      "format_optimization": formats,
      "script_generation": script,
      "title_intelligence": {"titles": titles},
      "thumbnail_intelligence": {"concepts": thumbnails},
      "experiment_engine": experiments,
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(result, indent=2), encoding="utf-8")
    _log(
      "content_intelligence_complete "
      f"items={len(items)} "
      f"best_topic={best_topic} "
      f"best_platform={formats['best_platform']}"
    )
    return result


def run_content_intelligence(
  content_items: list[dict[str, Any]] | None = None,
  topic_seed: str = "AI operators",
) -> dict[str, Any]:
  engine = ContentIntelligenceEngine()
  return engine.run(content_items=content_items, topic_seed=topic_seed)


def _build_parser() -> argparse.ArgumentParser:
  parser = argparse.ArgumentParser(description="VO3LK3R Content Intelligence Engine")
  parser.add_argument("--json", action="store_true", help="Print full JSON output")
  parser.add_argument("--topic", default="AI operators", help="Topic seed for generation")
  parser.add_argument(
    "--input",
    default="",
    help="Optional path to JSON array of content items",
  )
  return parser


def main() -> None:
  args = _build_parser().parse_args()
  payload: list[dict[str, Any]] | None = None

  if args.input:
    payload = json.loads(Path(args.input).read_text(encoding="utf-8"))

  result = run_content_intelligence(content_items=payload, topic_seed=args.topic)
  if args.json:
    print(json.dumps(result, indent=2))
    return

  print("status: ok")
  print(f"items: {result['scanned_items']}")
  print(f"best_topic: {result['topic_discovery']['top_topics'][0]['topic']}")
  print(f"best_platform: {result['format_optimization']['best_platform']}")
  print(f"output: {OUTPUT_PATH}")
  print(f"log: {LOG_PATH}")


if __name__ == "__main__":
  main()
