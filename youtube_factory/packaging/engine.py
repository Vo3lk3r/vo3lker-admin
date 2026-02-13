from __future__ import annotations

import json
import os
import re
from pathlib import Path

from youtube_factory.styles import get_style_profile


def _uniq_keep_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        key = item.strip()
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(key)
    return out


def _normalize_title(title: str) -> str:
    t = " ".join(title.split())
    # Collapse repeated leading "Warum".
    t = t.replace("Warum Warum ", "Warum ")
    t = t.replace("über Warum ", "über ")
    t = t.replace("mit Warum ", "mit ")
    t = t.replace(": Warum ", ": ")
    t = t.replace("??", "?")
    return t.strip()


def _slugify(value: str) -> str:
    lower = value.lower()
    lower = re.sub(r"[^a-z0-9]+", "-", lower)
    return lower.strip("-") or "topic"


def _build_conversion_links(topic: str, style: str, run_id: str | None = None) -> list[str]:
    base = (os.environ.get("VO3LK3R_CTA_BASE_URL") or "").strip().rstrip("/")
    if not base:
        base = "https://example.com"
    default_path = (os.environ.get("VO3LK3R_CTA_DEFAULT_PATH") or "/offer").strip()
    if not default_path.startswith("/"):
        default_path = "/" + default_path
    topic_slug = _slugify(topic)
    campaign = run_id or f"{style}-{topic_slug}"
    links = [
        f"{base}{default_path}?utm_source=youtube&utm_medium=organic&utm_campaign={campaign}&utm_content=desc_primary",
        f"{base}{default_path}?utm_source=youtube&utm_medium=organic&utm_campaign={campaign}&utm_content=comment_pin",
    ]
    return links


def _build_cta_route_plan(topic: str, style: str, run_id: str | None = None) -> list[dict[str, str]]:
    topic_slug = _slugify(topic)
    campaign = run_id or f"{style}-{topic_slug}"
    return [
        {
            "slot": "description_primary",
            "goal": "click",
            "utm_content": "desc_primary",
            "campaign": campaign,
        },
        {
            "slot": "pinned_comment",
            "goal": "lead",
            "utm_content": "comment_pin",
            "campaign": campaign,
        },
        {
            "slot": "chapter_midroll",
            "goal": "sale",
            "utm_content": "chapter_midroll",
            "campaign": campaign,
        },
    ]


def build_title_suggestions(topic: str, style: str, count: int = 20) -> list[str]:
    base = topic.strip().rstrip(".")
    base_no_warum = base[6:].strip() if base.lower().startswith("warum ") else base
    if not base_no_warum:
        base_no_warum = base
    profile = get_style_profile(style)
    prefixes = profile.get("metadata", {}).get("title_prefixes", [])
    benchmark_templates = profile.get("metadata", {}).get("benchmark_templates", [])
    templates = [
        "{base}: Der entscheidende Hebel",
        "Warum {base} jetzt alles verändert",
        "{base} in unter 60 Sekunden erklärt",
        "Die Wahrheit über {base}",
        "{base}: So sparst du täglich Zeit",
        "Stoppe Fehler mit {base}",
        "{base} ohne Blabla",
        "{base}: klare Schritte, bessere Resultate",
        "{base} für echte Umsetzung",
        "{base}: mein pragmatischer Ablauf",
        "{base}: 3 Fehler, die dich Zeit kosten",
        "{base}: 3 Schritte für sofortige Umsetzung",
        "{base}: Das hätte ich früher wissen müssen",
        "{base}: Was die meisten falsch machen",
        "{base}: Vom Chaos zur klaren Struktur",
        "{base}: So baust du Vorsprung auf",
        "{base}: Der einfache Plan für heute",
        "{base}: Direkt anwendbar, sofort messbar",
        "{base}: Ein Framework, das funktioniert",
        "{base}: Diese Regel ändert alles",
    ]
    templates.extend([str(tpl) for tpl in benchmark_templates if str(tpl).strip()])
    items = []
    for tpl in templates:
        lower = tpl.lower()
        use_no_warum = lower.startswith("warum {base}") or "über {base}" in lower or "mit {base}" in lower
        fmt_base = base_no_warum if use_no_warum else base
        items.append(tpl.format(base=fmt_base))
    for p in prefixes:
        items.extend(
            [
                f"{p}: {base}",
                f"{p} | {base}",
                f"{p} - {base} verständlich erklärt",
                f"{p}: So nutzt du {base} richtig",
            ]
        )
    normalized = [_normalize_title(item) for item in items]
    return _uniq_keep_order(normalized)[: max(10, count)]


def build_metadata(
    topic: str, caption_segments: list[dict[str, float | str]], style: str = "mystery_shock", run_id: str | None = None
) -> dict[str, object]:
    base = topic.strip().rstrip(".")
    profile = get_style_profile(style)
    style_cta = profile.get("metadata", {}).get(
        "description_cta",
        "Teste den Ablauf 24h und miss deine Ergebnisse.",
    )
    titles = build_title_suggestions(base, style=style, count=24)
    description = (
        f"Heute zeige ich dir eine klare Umsetzung zu: {base}.\n"
        "Direkt, konkret, reproduzierbar.\n"
        f"CTA: {style_cta}"
    )
    hashtags = ["#Produktivitaet", "#Faceless", "#YouTubeAutomation", "#Prozesse", "#Selbststaendig"]
    if style == "tech_authority":
        hashtags.extend(["#KI", "#AIAutomation", "#FutureSkills"])
    if style == "mystery_shock":
        hashtags.extend(["#Story", "#Enthuellung"])
    if style == "urban_impact":
        hashtags.extend(["#Mindset", "#Disziplin"])
    if style == "spiritual_deep":
        hashtags.extend(["#Bewusstsein", "#Spiritualitaet"])
    chapters = []
    for seg in caption_segments:
        start = float(seg["start"])
        mm = int(start // 60)
        ss = int(start % 60)
        chapters.append(f"{mm:02d}:{ss:02d} {seg['text']}")
    description_variants = [
        description,
        f"{description}\n\nWenn es dir hilft: Like, Abo und nächste Folge aktivieren.",
        f"{description}\n\nWelche Frage sollen wir als Nächstes in diesem Stil aufgreifen?",
    ]
    cta_variants = [
        str(style_cta),
        "Speichere das Video und setze heute den ersten Schritt um.",
        "Schreib deinen nächsten konkreten Schritt in die Kommentare.",
    ]
    conversion_links = _build_conversion_links(base, style=style, run_id=run_id)
    cta_route_plan = _build_cta_route_plan(base, style=style, run_id=run_id)
    conversion_link_mode = "live" if (os.environ.get("VO3LK3R_CTA_BASE_URL") or "").strip() else "placeholder"
    return {
        "title_suggestions": titles,
        "description": description,
        "description_variants": description_variants,
        "cta_variants": cta_variants,
        "hashtags": hashtags,
        "chapters": chapters,
        "style": style,
        "conversion_links": conversion_links,
        "cta_route_plan": cta_route_plan,
        "conversion_link_mode": conversion_link_mode,
    }


def write_metadata(path: Path, metadata: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")


def write_upload_kit(dist_dir: Path, metadata: dict[str, object]) -> dict[str, str]:
    kit_dir = dist_dir / "upload_kit"
    kit_dir.mkdir(parents=True, exist_ok=True)

    titles = metadata.get("title_suggestions", [])
    descriptions = metadata.get("description_variants", [metadata.get("description", "")])
    hashtags = metadata.get("hashtags", [])
    chapters = metadata.get("chapters", [])
    conversion_links = metadata.get("conversion_links", [])
    cta_route_plan = metadata.get("cta_route_plan", [])

    title_file = kit_dir / "title_candidates.txt"
    desc_file = kit_dir / "description.txt"
    hashtags_file = kit_dir / "hashtags.txt"
    chapters_file = kit_dir / "chapters.txt"
    links_file = kit_dir / "links.txt"
    cta_plan_file = kit_dir / "cta_plan.json"

    title_file.write_text("\n".join(f"- {t}" for t in titles), encoding="utf-8")
    desc_file.write_text("\n\n---\n\n".join(str(d) for d in descriptions), encoding="utf-8")
    hashtags_file.write_text(" ".join(str(h) for h in hashtags), encoding="utf-8")
    chapters_file.write_text("\n".join(str(c) for c in chapters), encoding="utf-8")
    links_file.write_text("\n".join(str(link) for link in conversion_links), encoding="utf-8")
    cta_plan_file.write_text(json.dumps(cta_route_plan, indent=2, ensure_ascii=False), encoding="utf-8")

    return {
        "dir": str(kit_dir),
        "title_candidates": str(title_file),
        "description": str(desc_file),
        "hashtags": str(hashtags_file),
        "chapters": str(chapters_file),
        "links": str(links_file),
        "cta_plan": str(cta_plan_file),
    }
