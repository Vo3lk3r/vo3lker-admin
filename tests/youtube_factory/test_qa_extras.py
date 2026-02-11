from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from youtube_factory.qa.engine import analyze_chapters, analyze_hook, analyze_thumbnail


def test_analyze_hook_ok(tmp_path: Path) -> None:
    script = tmp_path / "script.txt"
    script.write_text("Fakt ist: Das verändert alles.\nRest", encoding="utf-8")
    result = analyze_hook(script)
    assert result["hook_ok"] is True


def test_analyze_thumbnail_ok(tmp_path: Path) -> None:
    img_path = tmp_path / "thumb.png"
    img = Image.new("RGB", (1280, 720), color=(0, 0, 0))
    for x in range(640, 1280):
        for y in range(720):
            img.putpixel((x, y), (255, 255, 255))
    img.save(img_path)
    result = analyze_thumbnail(img_path)
    assert result["thumbnail_ok"] is True


def test_analyze_chapters_quality(tmp_path: Path) -> None:
    chapters = tmp_path / "chapters.json"
    payload = [
        {"title": "Hook", "text": "A"},
        {"title": "Setup", "text": "B"},
        {"title": "Payoff", "text": "C"},
        {"title": "CTA", "text": "D"},
    ]
    chapters.write_text(json.dumps(payload), encoding="utf-8")
    result = analyze_chapters(chapters)
    assert result["chapter_quality_ok"] is True
