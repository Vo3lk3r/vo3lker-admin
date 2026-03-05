from __future__ import annotations

import json
from pathlib import Path


def build_video(script: dict, voiceover_path: Path, visuals: list[dict], output_dir: Path) -> Path:
  output_dir.mkdir(parents=True, exist_ok=True)
  topic_slug = script["topic"].replace(" ", "_").replace(":", "").lower()
  video_manifest = {
    "topic": script["topic"],
    "voiceover": str(voiceover_path),
    "visuals": visuals,
    "status": "built",
  }
  out_path = output_dir / f"{topic_slug}_video.json"
  out_path.write_text(json.dumps(video_manifest, indent=2), encoding="utf-8")
  return out_path

