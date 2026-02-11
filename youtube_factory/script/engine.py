from __future__ import annotations

import json
from pathlib import Path

from youtube_factory.styles import get_style_profile


def generate_script(topic_text: str, style: str = "mystery_shock") -> tuple[str, list[dict[str, str]]]:
    topic_clean = " ".join(topic_text.split())
    s = get_style_profile(style)["script"]
    hook = f"{s['hook_prefix']} {topic_clean}"
    setup = str(s["setup"])
    payoff = str(s["payoff"])
    loop_cta = str(s["cta"])
    lines = [hook, setup, payoff, loop_cta]
    script = "\n".join(lines)
    chapters = [
        {"title": "Hook", "text": hook},
        {"title": "Setup", "text": setup},
        {"title": "Payoff", "text": payoff},
        {"title": "Loop/CTA", "text": loop_cta},
    ]
    return script, chapters


def write_script_and_chapters(
    script_path: Path, chapters_path: Path, script: str, chapters: list[dict[str, str]]
) -> None:
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text(script, encoding="utf-8")
    chapters_path.write_text(json.dumps(chapters, indent=2, ensure_ascii=False), encoding="utf-8")
