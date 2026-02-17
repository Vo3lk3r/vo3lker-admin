from __future__ import annotations

import shutil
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


def _gradient(
    draw: ImageDraw.ImageDraw, width: int, height: int, top: tuple[int, int, int], bottom: tuple[int, int, int]
) -> None:
    for y in range(height):
        ratio = y / max(1, height)
        color = (
            int(top[0] + (bottom[0] - top[0]) * ratio),
            int(top[1] + (bottom[1] - top[1]) * ratio),
            int(top[2] + (bottom[2] - top[2]) * ratio),
        )
        draw.line([(0, y), (width, y)], fill=color)


def _load_font(size: int) -> ImageFont.ImageFont:
    candidates = [
        Path("assets/fonts/Anton-Regular.ttf"),
        Path("assets/fonts/BebasNeue-Regular.ttf"),
        Path("assets/fonts/Oswald-Bold.ttf"),
        Path("C:/Windows/Fonts/impact.ttf"),
        Path("C:/Windows/Fonts/arialbd.ttf"),
        Path("C:/Windows/Fonts/segoeuib.ttf"),
    ]
    for p in candidates:
        try:
            if p.exists():
                return ImageFont.truetype(str(p), size=size)
        except Exception:
            continue
    try:
        return ImageFont.truetype("arialbd.ttf", size=size)
    except Exception:
        return ImageFont.load_default()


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
    _gradient(draw, width, height, top, bottom)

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


def _build_thumbnail_variant(
    path: Path, title: str, *, style: str, variant: int, width: int = 1280, height: int = 720
) -> None:
    thumb = get_style_profile(style)["thumbnail"]
    visual = get_style_profile(style)["visual"]
    top = _rgb(visual["bg_top"])
    bottom = _rgb(visual["bg_bottom"])
    accent = _rgb(thumb["accent"])
    text_color = _rgb(thumb["text"])
    image = Image.new("RGB", (width, height), color=top)
    draw = ImageDraw.Draw(image)
    headline_font = _load_font(max(44, width // 16))
    title_font = _load_font(max(34, width // 26))
    _gradient(draw, width, height, top, bottom)
    draw.rectangle([(0, int(height * 0.58)), (width, height)], fill=(0, 0, 0))

    if variant == 0:
        draw.rectangle([(40, 40), (width - 40, int(height * 0.5))], fill=(0, 0, 0))
        draw.rectangle([(40, 40), (width - 40, height - 40)], outline=accent, width=8)
        hx, hy = 80, 80
    elif variant == 1:
        draw.rectangle([(30, 30), (width - 30, 170)], fill=accent)
        draw.rectangle([(30, int(height * 0.52)), (width - 30, height - 30)], fill=(0, 0, 0))
        hx, hy = 64, 60
    else:
        draw.polygon(
            [(0, int(height * 0.2)), (int(width * 0.55), 0), (width, int(height * 0.18)), (width, int(height * 0.36)), (0, int(height * 0.52))],
            fill=(0, 0, 0),
        )
        draw.rectangle([(40, 40), (width - 40, height - 40)], outline=text_color, width=5)
        hx, hy = 76, 72

    headline = str(thumb["headline"]).upper()[:40]
    title_lines = _wrap_text(title.strip().upper(), 28)[:2]
    draw.text(
        (hx, hy),
        headline,
        fill=text_color,
        font=headline_font,
        stroke_width=4,
        stroke_fill=(0, 0, 0),
    )
    ty = int(height * 0.64)
    for line in title_lines:
        draw.text(
            (72, ty),
            line,
            fill=accent,
            font=title_font,
            stroke_width=3,
            stroke_fill=(0, 0, 0),
        )
        ty += int(height * 0.11)
    image.save(path)


def _score_thumbnail(path: Path, headline: str) -> float:
    img = Image.open(path).convert("L")
    hist = img.histogram()
    total = max(1, sum(hist))
    mean = sum(i * c for i, c in enumerate(hist)) / total
    var = sum(((i - mean) ** 2) * c for i, c in enumerate(hist)) / total
    contrast = (var**0.5) / 255.0
    words = len([w for w in headline.split() if w.strip()])
    word_score = 1.0 if 3 <= words <= 6 else 0.75
    return (contrast * 0.7) + (word_score * 0.3)


def build_thumbnail(path: Path, title: str, width: int = 1280, height: int = 720, style: str = "mystery_shock") -> None:
    result = build_thumbnail_variants(
        path.parent, title=title, style=style, width=width, height=height, keep_candidates=False
    )
    shutil.copyfile(result["selected_path"], path)


def build_thumbnail_variants(
    out_dir: Path, title: str, *, style: str, width: int = 1280, height: int = 720, keep_candidates: bool = True
) -> dict[str, object]:
    out_dir.mkdir(parents=True, exist_ok=True)
    thumb = get_style_profile(style)["thumbnail"]
    candidates: list[dict[str, object]] = []
    for variant in range(3):
        candidate_path = out_dir / f"thumbnail_v{variant + 1}.png"
        _build_thumbnail_variant(candidate_path, title, style=style, variant=variant, width=width, height=height)
        score = _score_thumbnail(candidate_path, str(thumb["headline"]))
        candidates.append({"variant": variant + 1, "path": str(candidate_path), "score": score})
    best = sorted(candidates, key=lambda item: float(item["score"]), reverse=True)[0]
    selected = out_dir / "thumbnail_selected.png"
    shutil.copyfile(Path(str(best["path"])), selected)
    if not keep_candidates:
        for item in candidates:
            p = Path(str(item["path"]))
            if p.exists():
                p.unlink()
    return {
        "selected_variant": int(best["variant"]),
        "selected_path": str(selected),
        "candidates": candidates,
    }
