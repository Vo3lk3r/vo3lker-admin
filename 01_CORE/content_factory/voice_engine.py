from __future__ import annotations

from pathlib import Path


def generate_voiceover(script: dict, output_dir: Path) -> Path:
  output_dir.mkdir(parents=True, exist_ok=True)
  topic_slug = script["topic"].replace(" ", "_").replace(":", "").lower()
  out_path = output_dir / f"{topic_slug}_voiceover.txt"
  voice_text = "\n".join([script["hook"], *script["body"], script["cta"]])
  out_path.write_text(voice_text, encoding="utf-8")
  return out_path

