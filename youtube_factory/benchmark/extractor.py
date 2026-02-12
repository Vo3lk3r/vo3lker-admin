from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

CHANNEL_STYLE_MAP: dict[str, str] = {
    "maskedcreator2099": "mystery_shock",
    "secret origins": "mystery_shock",
    "nextlevelsouldeutsch": "spiritual_deep",
    "kianush": "urban_impact",
    "everlast ai": "tech_authority",
}


@dataclass
class ChannelBenchmark:
    name: str
    channel_url: str
    video_urls: list[str]
    style: str
    title_samples: list[str]


def parse_channel_benchmarks(path: Path) -> list[ChannelBenchmark]:
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    out: list[ChannelBenchmark] = []
    current_name = ""
    current_channel = ""
    current_videos: list[str] = []
    for raw in lines:
        line = raw.strip()
        m_name = re.match(r"^- `(.+?)`$", line)
        if m_name:
            if current_name and current_channel and current_videos:
                style = resolve_style_for_channel(current_name)
                out.append(ChannelBenchmark(current_name, current_channel, current_videos[:], style, []))
            current_name = m_name.group(1).strip()
            current_channel = ""
            current_videos = []
            continue
        m_channel = re.match(r"^- Channel:\s*(https?://\S+)$", line)
        if m_channel:
            current_channel = m_channel.group(1)
            continue
        m_video = re.match(r"^- Video:\s*(https?://\S+)$", line)
        if m_video:
            current_videos.append(m_video.group(1))
    if current_name and current_channel and current_videos:
        style = resolve_style_for_channel(current_name)
        out.append(ChannelBenchmark(current_name, current_channel, current_videos[:], style, []))
    return out


def apply_manual_titles(
    benchmarks: list[ChannelBenchmark], manual_titles: dict[str, list[str]]
) -> list[ChannelBenchmark]:
    out: list[ChannelBenchmark] = []
    by_lower = {k.strip().lower(): [str(x) for x in v] for k, v in manual_titles.items()}
    for b in benchmarks:
        titles = by_lower.get(b.name.strip().lower(), [])
        out.append(ChannelBenchmark(b.name, b.channel_url, b.video_urls[:], b.style, titles))
    return out


def merge_title_maps(*maps: dict[str, list[str]]) -> dict[str, list[str]]:
    merged: dict[str, list[str]] = {}
    for mp in maps:
        for channel, titles in mp.items():
            key = str(channel).strip().lower()
            bucket = merged.setdefault(key, [])
            for t in titles:
                title = str(t).strip()
                if title and title not in bucket:
                    bucket.append(title)
    return merged


def apply_title_map(benchmarks: list[ChannelBenchmark], title_map: dict[str, list[str]]) -> list[ChannelBenchmark]:
    out: list[ChannelBenchmark] = []
    by_lower = {k.strip().lower(): [str(x) for x in v] for k, v in title_map.items()}
    for b in benchmarks:
        titles = by_lower.get(b.name.strip().lower(), b.title_samples)
        out.append(ChannelBenchmark(b.name, b.channel_url, b.video_urls[:], b.style, titles))
    return out


def resolve_style_for_channel(name: str) -> str:
    key = name.strip().lower()
    if key in CHANNEL_STYLE_MAP:
        return CHANNEL_STYLE_MAP[key]
    if "soul" in key or "spiritual" in key:
        return "spiritual_deep"
    if "ai" in key or "tech" in key:
        return "tech_authority"
    if "mask" in key or "secret" in key:
        return "mystery_shock"
    return "urban_impact"


def build_style_overrides(benchmarks: list[ChannelBenchmark]) -> dict[str, Any]:
    per_style: dict[str, dict[str, Any]] = {}
    for item in benchmarks:
        style = item.style
        agg = per_style.setdefault(
            style,
            {
                "channels": [],
                "video_count": 0,
                "question_titles": 0,
                "exclaim_titles": 0,
                "digit_titles": 0,
            },
        )
        agg["channels"].append(item.name)
        agg["video_count"] += len(item.video_urls)
        title_pool = [t for t in item.title_samples if t.strip()]
        for title in title_pool:
            token = title.lower()
            if "?" in token:
                agg["question_titles"] += 1
            if "!" in token:
                agg["exclaim_titles"] += 1
            if any(ch.isdigit() for ch in token):
                agg["digit_titles"] += 1

    overrides: dict[str, Any] = {}
    for style, stats in per_style.items():
        channels = sorted({str(x) for x in stats["channels"]})
        sample_count = len([t for b in benchmarks if b.style == style for t in b.title_samples if t.strip()])
        denom = sample_count if sample_count > 0 else 1
        question_weight = 0.0 if sample_count == 0 else stats["question_titles"] / denom
        number_weight = 0.0 if sample_count == 0 else stats["digit_titles"] / denom
        hook_templates = base_hook_templates(style)
        if question_weight >= 0.2:
            hook_templates.append("Warum {topic} gerade jetzt entscheidend ist?")
        if number_weight >= 0.2:
            hook_templates.append("3 Dinge, die du bei {topic} sofort besser machen kannst")
        title_templates = base_title_templates(style)
        if question_weight >= 0.2:
            title_templates.append("Warum {base} jetzt den Unterschied macht")
        if number_weight >= 0.2:
            title_templates.append("3 Fehler bei {base}, die dich Reichweite kosten")
        overrides[style] = {
            "script": {
                "hook_templates": dedupe(hook_templates),
                "setup_variants": base_setup_variants(style),
                "payoff_variants": base_payoff_variants(style),
                "cta_variants": base_cta_variants(style),
            },
            "metadata": {
                "benchmark_templates": dedupe(title_templates),
                "benchmark_channels": channels,
            },
            "_benchmark": {
                "video_count": stats["video_count"],
                "channels": channels,
                "question_weight": round(question_weight, 3),
                "number_weight": round(number_weight, 3),
            },
        }
    return overrides


def dedupe(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        k = item.strip()
        if not k or k in seen:
            continue
        seen.add(k)
        out.append(k)
    return out


def base_hook_templates(style: str) -> list[str]:
    if style == "mystery_shock":
        return [
            "Unglaublich, aber wahr: {topic}",
            '"{topic}" wird komplett unterschätzt',
            "Die unbequeme Wahrheit zu {topic}",
        ]
    if style == "spiritual_deep":
        return [
            "Eine Frage, die alles verändert: {topic}",
            "Was {topic} über deinen inneren Fokus verrät",
            "Wenn {topic} dich triggert, hör genau hin",
        ]
    if style == "urban_impact":
        return [
            "Klare Ansage: {topic}",
            "Kein Blabla: So gewinnst du mit {topic}",
            "Wenn {topic} nicht wirkt, liegt es daran",
        ]
    return [
        "Fakt ist: {topic}",
        "Die Daten zeigen, warum {topic} jetzt zählt",
        "So nutzt du {topic} mit echtem Vorsprung",
    ]


def base_setup_variants(style: str) -> list[str]:
    if style == "tech_authority":
        return [
            "Im KI-Umfeld entscheidet nicht Lautstärke, sondern ein messbares System.",
            "Die meisten scheitern nicht an Tools, sondern an fehlender Methodik.",
        ]
    return [
        "Die meisten sehen nur die Oberfläche. Der Hebel liegt im System dahinter.",
        "Ohne klare Struktur bleibt selbst guter Content unter seinen Möglichkeiten.",
    ]


def base_payoff_variants(style: str) -> list[str]:
    if style == "urban_impact":
        return [
            "Mit klaren Prioritäten steigt Output und Qualität sofort sichtbar.",
            "Ein sauberer Ablauf gibt dir Reichweite, statt dich zu überfordern.",
        ]
    return [
        "Wenn du das Muster erkennst, wird aus Zufall ein reproduzierbarer Prozess.",
        "Der Unterschied ist nicht Talent, sondern ein System, das täglich liefert.",
    ]


def base_cta_variants(style: str) -> list[str]:
    if style == "spiritual_deep":
        return [
            "Notiere deinen nächsten ruhigen, klaren Schritt und setze ihn heute um.",
            "Wenn du mehr davon willst: kommentiere dein Thema fuer die naechste Folge.",
        ]
    return [
        "Nimm einen Schritt daraus und setze ihn heute um.",
        "Kommentiere dein naechstes Thema und wir bauen die naechste Folge darauf.",
    ]


def base_title_templates(style: str) -> list[str]:
    common = [
        "{base}: Der Hebel, den fast alle uebersehen",
        "{base}: Klarer Prozess statt Zufall",
    ]
    if style == "mystery_shock":
        return common + [
            '"{base}" - was dir niemand ehrlich sagt',
            "Die Wahrheit ueber {base}",
        ]
    if style == "spiritual_deep":
        return common + [
            "{base}: Tiefe Klarheit in 4 Schritten",
            "Was {base} mit deinem Fokus macht",
        ]
    if style == "urban_impact":
        return common + [
            "{base}: Ohne Ausreden, mit Ergebnis",
            "{base}: Direkt. Hart. Wirksam.",
        ]
    return common + [
        "{base}: Daten, System, Ergebnis",
        "{base}: Das Framework fuer 2026",
    ]
