from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def _wrap_text(text: str, width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current: list[str] = []
    for word in words:
        trial = " ".join(current + [word])
        if len(trial) <= width:
            current.append(word)
        else:
            lines.append(" ".join(current))
            current = [word]
    if current:
        lines.append(" ".join(current))
    return lines or [text]


def render_slide_image(path: Path, text: str, width: int, height: int, progress: float) -> None:
    image = Image.new("RGB", (width, height), color=(13, 18, 28))
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default()

    for y in range(height):
        shade = int(24 + (y / max(1, height)) * 56)
        draw.line([(0, y), (width, y)], fill=(shade // 3, shade // 2, shade))

    bar_margin = int(width * 0.08)
    bar_top = int(height * 0.88)
    bar_h = max(8, height // 80)
    draw.rectangle([(bar_margin, bar_top), (width - bar_margin, bar_top + bar_h)], fill=(60, 70, 88))
    fill_w = int((width - 2 * bar_margin) * max(0.0, min(1.0, progress)))
    draw.rectangle([(bar_margin, bar_top), (bar_margin + fill_w, bar_top + bar_h)], fill=(245, 189, 64))

    wrapped = _wrap_text(text, 38 if width > height else 28)
    y = int(height * 0.22)
    for line in wrapped:
        x = int(width * 0.08)
        draw.text((x, y), line, fill=(245, 248, 252), font=font)
        y += int(height * 0.07)

    image.save(path)


def build_thumbnail(path: Path, title: str, width: int = 1280, height: int = 720) -> None:
    image = Image.new("RGB", (width, height), color=(12, 16, 24))
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default()
    for y in range(height):
        shade = int(20 + (y / max(1, height)) * 80)
        draw.line([(0, y), (width, y)], fill=(shade, shade // 2, 20))
    draw.rectangle([(60, 60), (width - 60, height - 60)], outline=(255, 200, 50), width=4)
    draw.text((96, 140), "PROZESS > TOOLS", fill=(255, 255, 255), font=font)
    draw.text((96, 220), title[:80], fill=(255, 220, 120), font=font)
    image.save(path)
