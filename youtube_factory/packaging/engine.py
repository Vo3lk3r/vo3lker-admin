from __future__ import annotations

import json
from pathlib import Path


def build_metadata(topic: str, caption_segments: list[dict[str, float | str]]) -> dict[str, object]:
    base = topic.strip().rstrip(".")
    titles = [
        f"{base}: Der Prozess-Shortcut",
        f"Weniger Chaos mit {base}",
        f"{base} in 60 Sekunden erklärt",
        f"Die Wahrheit über {base}",
        f"{base}: So sparst du täglich Zeit",
        f"Stoppe Zeitverlust mit {base}",
        f"{base} ohne Tool-Wahn",
        f"{base}: klare Schritte, bessere Resultate",
        f"{base} für echte Umsetzung",
        f"{base}: mein pragmatischer Ablauf",
    ]
    description = (
        "Heute zeige ich dir einen einfachen Ablauf, der sofort umsetzbar ist.\n"
        "Kein Tool-Hype, nur klare Schritte.\n"
        "CTA: Teste den Ablauf 24h und miss deine Ergebnisse."
    )
    hashtags = ["#Produktivitaet", "#Faceless", "#YouTubeAutomation", "#Prozesse", "#Selbststaendig"]
    chapters = []
    for seg in caption_segments:
        start = float(seg["start"])
        mm = int(start // 60)
        ss = int(start % 60)
        chapters.append(f"{mm:02d}:{ss:02d} {seg['text']}")
    return {
        "title_suggestions": titles,
        "description": description,
        "hashtags": hashtags,
        "chapters": chapters,
    }


def write_metadata(path: Path, metadata: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
