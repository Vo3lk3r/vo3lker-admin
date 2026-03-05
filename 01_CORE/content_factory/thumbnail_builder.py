from __future__ import annotations

import json
from pathlib import Path


def generate_thumbnail(topic: str, output_dir: Path) -> Path:
  output_dir.mkdir(parents=True, exist_ok=True)
  thumbnail = {
    "topic": topic,
    "concept": "Split-screen before/after workflow",
    "text_overlay": "SHIP FASTER",
    "palette": ["#0B132B", "#1C2541", "#5BC0BE"],
  }
  topic_slug = topic.replace(" ", "_").replace(":", "").lower()
  out_path = output_dir / f"{topic_slug}_thumbnail.json"
  out_path.write_text(json.dumps(thumbnail, indent=2), encoding="utf-8")
  return out_path

