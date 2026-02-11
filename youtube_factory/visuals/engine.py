from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from youtube_factory.styles import get_style_profile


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


def _rgb(value: object) -> tuple[int, int, int]:
    if isinstance(value, tuple) and len(value) == 3:
        return int(value[0]), int(value[1]), int(value[2])
    if isinstance(value, list) and len(value) == 3:
        return int(value[0]), int(value[1]), int(value[2])
    return 255, 255, 255


def render_slide_image(
    path: Path,
    text: str,
    width: int,
    height: int,
    progress: float,
    style: str = "mystery_shock",
    template_variant: int = 0,
) -> None:
    visual = get_style_profile(style)["visual"]
    top = _rgb(visual["bg_top"])
    bottom = _rgb(visual["bg_bottom"])
    image = Image.new("RGB", (width, height), color=top)
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default()

    for y in range(height):
        ratio = y / max(1, height)
        color = (
            int(top[0] + (bottom[0] - top[0]) * ratio),
            int(top[1] + (bottom[1] - top[1]) * ratio),
            int(top[2] + (bottom[2] - top[2]) * ratio),
        )
        draw.line([(0, y), (width, y)], fill=color)

    bar_margin = int(width * 0.08)
    bar_top = int(height * 0.88)
    bar_h = max(8, height // 80)
    draw.rectangle([(bar_margin, bar_top), (width - bar_margin, bar_top + bar_h)], fill=_rgb(visual["bar_base"]))
    fill_w = int((width - 2 * bar_margin) * max(0.0, min(1.0, progress)))
    draw.rectangle([(bar_margin, bar_top), (bar_margin + fill_w, bar_top + bar_h)], fill=_rgb(visual["bar_fill"]))

    wrapped = _wrap_text(text, 38 if width > height else 28)
    if template_variant % 3 == 0:
        y = int(height * 0.22)
        x_ratio = 0.08
    elif template_variant % 3 == 1:
        y = int(height * 0.36)
        x_ratio = 0.12
    else:
        y = int(height * 0.16)
        x_ratio = 0.06
    for line in wrapped:
        x = int(width * x_ratio)
        draw.text((x, y), line, fill=_rgb(visual["text"]), font=font)
        y += int(height * 0.07)

    image.save(path)


def build_thumbnail(path: Path, title: str, width: int = 1280, height: int = 720, style: str = "mystery_shock") -> None:
    thumb = get_style_profile(style)["thumbnail"]
    visual = get_style_profile(style)["visual"]
    top = _rgb(visual["bg_top"])
    bottom = _rgb(visual["bg_bottom"])
    image = Image.new("RGB", (width, height), color=top)
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default()
    for y in range(height):
        ratio = y / max(1, height)
        color = (
            int(top[0] + (bottom[0] - top[0]) * ratio),
            int(top[1] + (bottom[1] - top[1]) * ratio),
            int(top[2] + (bottom[2] - top[2]) * ratio),
        )
        draw.line([(0, y), (width, y)], fill=color)
    draw.rectangle([(60, 60), (width - 60, height - 60)], outline=_rgb(thumb["accent"]), width=4)
    draw.text((96, 140), str(thumb["headline"]), fill=_rgb(thumb["text"]), font=font)
    draw.text((96, 220), title[:80], fill=_rgb(thumb["accent"]), font=font)
    image.save(path)
