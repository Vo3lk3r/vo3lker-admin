from __future__ import annotations

import json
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


def build_title_suggestions(topic: str, style: str, count: int = 20) -> list[str]:
    base = topic.strip().rstrip(".")
    profile = get_style_profile(style)
    prefixes = profile.get("metadata", {}).get("title_prefixes", [])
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
    items = [tpl.format(base=base) for tpl in templates]
    for p in prefixes:
        items.extend(
            [
                f"{p}: {base}",
                f"{p} | {base}",
                f"{p} - {base} verständlich erklärt",
                f"{p}: So nutzt du {base} richtig",
            ]
        )
    return _uniq_keep_order(items)[: max(10, count)]


def build_metadata(
    topic: str, caption_segments: list[dict[str, float | str]], style: str = "mystery_shock"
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
    return {
        "title_suggestions": titles,
        "description": description,
        "description_variants": description_variants,
        "cta_variants": cta_variants,
        "hashtags": hashtags,
        "chapters": chapters,
        "style": style,
    }


def write_metadata(path: Path, metadata: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
