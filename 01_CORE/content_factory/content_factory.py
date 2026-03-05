from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

from analytics_collector import collect_analytics
from metadata_generator import generate_metadata
from script_engine import generate_scripts
from thumbnail_builder import generate_thumbnail
from topic_engine import generate_topics
from uploader import upload_content
from video_builder import build_video
from visual_engine import create_visuals
from voice_engine import generate_voiceover

BASE_DIR = Path(__file__).resolve().parent
LOG_PATH = BASE_DIR / "content_factory.log"
OUTPUT_DIR = BASE_DIR / "output"


def _log(message: str) -> None:
  LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
  with LOG_PATH.open("a", encoding="utf-8") as handle:
    handle.write(f"{dt.datetime.now(dt.UTC).isoformat()} {message}\n")


def run_content_factory(seed: str = "AI operator systems", topic_count: int = 3) -> dict:
  _log(f"factory_start seed={seed} topic_count={topic_count}")
  OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

  topics = generate_topics(seed=seed, count=topic_count)
  scripts = generate_scripts(topics)
  productions = []

  for script in scripts:
    visuals = create_visuals(script)
    voiceover_path = generate_voiceover(script, OUTPUT_DIR / "voiceovers")
    video_path = build_video(script, voiceover_path, visuals, OUTPUT_DIR / "videos")
    thumbnail_path = generate_thumbnail(script["topic"], OUTPUT_DIR / "thumbnails")
    metadata = generate_metadata(script["topic"])
    upload_result = upload_content(video_path, thumbnail_path, metadata)
    analytics = collect_analytics(upload_result)

    productions.append(
      {
        "topic": script["topic"],
        "script": script,
        "voiceover": str(voiceover_path),
        "visuals": visuals,
        "video": str(video_path),
        "thumbnail": str(thumbnail_path),
        "metadata": metadata,
        "upload": upload_result,
        "analytics": analytics,
      }
    )

  result = {
    "status": "ok",
    "generated_at_utc": dt.datetime.now(dt.UTC).isoformat(),
    "seed": seed,
    "topic_count": len(topics),
    "productions": productions,
  }
  output_file = OUTPUT_DIR / "content_factory_output.json"
  output_file.write_text(json.dumps(result, indent=2), encoding="utf-8")
  _log(f"factory_complete topic_count={len(topics)} output={output_file}")
  return result


def _build_parser() -> argparse.ArgumentParser:
  parser = argparse.ArgumentParser(description="VO3LK3R Content Factory Engine")
  parser.add_argument("--seed", default="AI operator systems", help="Topic seed")
  parser.add_argument("--topics", type=int, default=3, help="Number of topics")
  parser.add_argument("--json", action="store_true", help="Print full JSON output")
  return parser


def main() -> None:
  args = _build_parser().parse_args()
  result = run_content_factory(seed=args.seed, topic_count=args.topics)
  if args.json:
    print(json.dumps(result, indent=2))
    return

  print("status: ok")
  print(f"topics_generated: {result['topic_count']}")
  print(f"output: {OUTPUT_DIR / 'content_factory_output.json'}")
  print(f"log: {LOG_PATH}")


if __name__ == "__main__":
  main()

