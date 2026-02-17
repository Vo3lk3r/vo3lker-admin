from __future__ import annotations

import hashlib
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


def _pick_deterministic(items: list[str], seed: str) -> str:
    if not items:
        return ""
    digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()
    idx = int(digest[:8], 16) % len(items)
    return items[idx]


def _trim_title(title: str, limit: int = 60) -> str:
    raw = " ".join(str(title).split()).strip()
    if len(raw) <= limit:
        return raw
    cut = raw[: limit - 1].rstrip()
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0].strip()
    return f"{cut}…"


def normalize_video_brief(
    brief: dict[str, object] | None,
    *,
    topic_fallback: str = "",
    style_fallback: str = "mystery_shock",
    tts_provider_fallback: str = "auto",
) -> dict[str, object]:
    data = dict(brief or {})
    assumptions: list[str] = []

    topic = str(data.get("topic_or_niche", "")).strip() or topic_fallback.strip()
    hard_block = not bool(topic)

    video_length = str(data.get("video_length", "")).strip().lower()
    if video_length not in {"short_30_60s", "mid_3_8m", "long_8_15m"}:
        video_length = "mid_3_8m"
        assumptions.append("Video-Laenge auf mid_3_8m gesetzt.")

    language = str(data.get("language", "")).strip().lower() or "de"
    if language != "de":
        assumptions.append("Sprache auf DE-first normalisiert.")
        language = "de"

    target_viewer = str(data.get("target_viewer", "")).strip().lower()
    if target_viewer not in {"beginner", "intermediate"}:
        target_viewer = "beginner-intermediate"
        assumptions.append("Zielgruppe auf beginner-intermediate gesetzt.")

    goal = str(data.get("goal", "")).strip().lower()
    if goal not in {"educate", "sell", "lead_magnet"}:
        goal = "educate"
        assumptions.append("Goal auf educate gesetzt.")

    style = str(data.get("style", "")).strip() or style_fallback
    if not style:
        style = "mystery_shock"

    assets_raw = data.get("assets_available", [])
    assets_available = [str(x).strip() for x in assets_raw] if isinstance(assets_raw, list) else []

    toolchain = data.get("toolchain", {})
    toolchain_dict = dict(toolchain) if isinstance(toolchain, dict) else {}
    if not toolchain_dict:
        toolchain_dict = {"editor": "capcut_or_davinci", "tts_provider": tts_provider_fallback, "gen_tools": []}
        assumptions.append("Toolchain auf bestehende Factory Defaults gesetzt.")

    constraints = data.get("constraints", {})
    constraints_dict = dict(constraints) if isinstance(constraints, dict) else {}
    must_have = constraints_dict.get("must_have", [])
    must_not = constraints_dict.get("must_not", [])
    compliance_flags = constraints_dict.get("compliance_flags", [])
    constraints_norm = {
        "must_have": [str(x).strip() for x in must_have] if isinstance(must_have, list) else [],
        "must_not": [str(x).strip() for x in must_not] if isinstance(must_not, list) else [],
        "compliance_flags": [str(x).strip().lower() for x in compliance_flags]
        if isinstance(compliance_flags, list)
        else [],
    }

    brand = data.get("brand_preset", {})
    brand_dict = dict(brand) if isinstance(brand, dict) else {}
    if not brand_dict:
        brand_dict = {
            "colors": ["#0F172A", "#E2E8F0"],
            "font_family": "Montserrat",
            "logo_path": "",
            "lower_third_style": "clean_minimal",
        }
        assumptions.append("Brand-Preset auf clean-minimal gesetzt.")

    risky_tokens = {"finance", "medical", "legal", "medizin", "gesundheit", "recht", "finanz", "anlage"}
    flag_hits = set(constraints_norm["compliance_flags"])
    topic_lower = topic.lower()
    has_topic_risk = any(token in topic_lower for token in risky_tokens)
    if {"finance", "medical", "legal"} & flag_hits or has_topic_risk:
        risk_level = "high"
    elif flag_hits:
        risk_level = "med"
    else:
        risk_level = "low"

    assumptions = assumptions[:3]
    return {
        "topic_or_niche": topic,
        "video_length": video_length,
        "language": language,
        "target_viewer": target_viewer,
        "goal": goal,
        "style": style,
        "assets_available": assets_available,
        "toolchain": toolchain_dict,
        "constraints": constraints_norm,
        "brand_preset": brand_dict,
        "risk_level": risk_level,
        "assumptions_used": assumptions,
        "hard_block": hard_block,
    }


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
    topic: str,
    caption_segments: list[dict[str, float | str]],
    style: str = "mystery_shock",
    run_id: str | None = None,
    cta_copy_variant: str = "A",
) -> dict[str, object]:
    base = topic.strip().rstrip(".")
    profile = get_style_profile(style)
    style_cta = profile.get("metadata", {}).get(
        "description_cta",
        "Teste den Ablauf 24h und miss deine Ergebnisse.",
    )
    titles = build_title_suggestions(base, style=style, count=24)
    copy_variant = str(cta_copy_variant or "A").strip().upper()
    if copy_variant not in {"A", "B"}:
        copy_variant = "A"
    description_a = (
        f"Wenn du {base} heute sauber umsetzt, sparst du messbar Zeit und Fehler.\n"
        "Du bekommst 3 klare Schritte + ein direkt nutzbares Beispiel.\n"
        f"Nächster Schritt: {style_cta} Link in der Beschreibung."
    )
    description_b = (
        f"Stoppe Zeitverlust bei {base}: setze es heute in 3 klaren Schritten um.\n"
        "Sieh das Beispiel bis zum Ende und kopiere den Ablauf direkt.\n"
        f"Jetzt umsetzen: {style_cta} Link in der Beschreibung."
    )
    description = description_b if copy_variant == "B" else description_a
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
        f"{description}\n\nKommentiere deinen nächsten konkreten Schritt mit 'START'.",
        f"{description}\n\nWenn du die Vorlage willst, nutze den ersten Link in der Beschreibung.",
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
        "cta_copy_variant": copy_variant,
    }


def _word_target_for_length(video_length: str) -> str:
    if video_length == "short_30_60s":
        return "120-160 Wörter"
    if video_length == "long_8_15m":
        return "1200-1800 Wörter"
    return "650-1100 Wörter"


def _build_script_package(brief: dict[str, object], seed: str) -> dict[str, object]:
    topic = str(brief["topic_or_niche"]).strip()
    goal = str(brief["goal"]).strip()
    video_length = str(brief["video_length"]).strip()
    risk_level = str(brief["risk_level"]).strip()

    hook_templates = [
        "In {dauer} zeige ich dir, wie du {topic} ohne Chaos umsetzt.",
        "Wenn du {topic} systematisch angehst, bekommst du messbare Resultate.",
    ]
    duration_text = {"short_30_60s": "unter einer Minute", "mid_3_8m": "wenigen Minuten", "long_8_15m": "10 Minuten"}
    hook_tpl = _pick_deterministic(hook_templates, f"{seed}:hook")
    hook = hook_tpl.format(topic=topic, dauer=duration_text.get(video_length, "wenigen Minuten"))
    promise = f"Du bekommst einen klaren Ablauf, den du direkt auf {topic} anwenden kannst."

    if video_length == "short_30_60s":
        step_count = 3
    elif video_length == "long_8_15m":
        step_count = 7
    else:
        step_count = 5
    steps = [f"Schritt {idx}: Konkrete Aktion fuer {topic} mit klarem Ergebnis." for idx in range(1, step_count + 1)]
    proof = "Dieser Ablauf folgt den Factory-QA-Gates fuer Hook, Audio, Captions und CTA."

    primary_cta = "Schreib deinen naechsten konkreten Schritt in die Kommentare."
    if goal == "sell":
        primary_cta = "Nutze den Link in der Beschreibung und pruefe das Angebot."
    if goal == "lead_magnet":
        primary_cta = "Lade den Guide ueber den Link in der Beschreibung herunter."

    disclaimer = ""
    if risk_level == "high":
        disclaimer = "Hinweis: Das ist Bildung, keine individuelle Rechts-, Finanz- oder Medizinberatung."

    return {
        "hook": [hook],
        "promise": promise,
        "word_target": _word_target_for_length(video_length),
        "steps": steps,
        "proof_line": proof,
        "cta_primary": primary_cta,
        "disclaimer": disclaimer,
    }


def _build_voice_package(brief: dict[str, object], script_pkg: dict[str, object]) -> dict[str, object]:
    topic = str(brief["topic_or_niche"])
    emphasis = ["klar", "Ablauf", "Ergebnis", "Hook", "Schritt", "CTA", "Fokus", "Qualitaet"]
    return {
        "tts_directions": {
            "pace": "medium mit intentionalen Pausen",
            "emotion": "selbstbewusst, ruhig, teacher",
            "pronunciation_notes": [f"{topic}: klare Silbentrennung", "CTA: als einzelne Buchstaben sprechen"],
            "emphasis_keywords": emphasis,
        },
        "variants": {
            "V1_neutral_pro": "Ruhig, praezise, gleichmaessige Betonung.",
            "V2_energetic_pro": "Etwas schneller, mehr Druck auf Outcome-Woerter.",
        },
        "anti_robot_fixes": [
            "Komma-Pausen in langen Saetzen setzen.",
            "Saetze ueber 16 Woerter kuerzen.",
            "Satzanfaenge systematisch variieren.",
            "Natuerliche Kontraktionen verwenden, wo sprachlich passend.",
        ],
    }


def _build_visual_plan(brief: dict[str, object], script_pkg: dict[str, object]) -> dict[str, object]:
    steps = [str(s) for s in script_pkg.get("steps", [])]
    scene_count = min(8, max(4, len(steps) + 2))
    visual_types = ["screen_recording", "motion_text", "b_roll", "infographic", "screen_recording", "motion_text"]
    overlays = ["step_label", "lower_third", "checklist", "timeline"]
    scenes = []
    for idx in range(scene_count):
        scenes.append(
            {
                "scene": idx + 1,
                "visual_type": visual_types[idx % len(visual_types)],
                "on_screen_text": f"Kernpunkt {idx + 1} klar umgesetzt",
                "motion_cue": ["zoom", "slide", "fade", "pan"][idx % 4],
                "broll_type": ["ui_screen", "stock_abstract", "animated_icons", "chart_overlay", "code_snippet"][
                    idx % 5
                ],
                "overlay_style": overlays[idx % len(overlays)],
                "ui_rule": "Ein Fokus pro Szene, UI-Zoom + Cursor-Hervorhebung.",
            }
        )
    return {
        "scenes": scenes,
        "caption_style": "Max 2 Zeilen, gross, hoher Kontrast, Keywords hervorgehoben.",
    }


def _build_editing_audio_recipe() -> dict[str, object]:
    return {
        "cut_rules": [
            "Dead-Air entfernen.",
            "Jump Cuts alle 1-2 Saetze.",
            "Pattern Interrupt alle 3-7 Sekunden.",
            "Keine visuelle Zone laenger als 8 Sekunden.",
        ],
        "audio_chain": [
            "Noise Reduction light",
            "EQ: Low Cut + Clarity Boost",
            "Compressor moderat",
            "De-Esser leicht",
            "Limiter: True Peak <= -1 dB",
        ],
        "caption_timing": {"avg_cps_max": 17, "max_cps_max": 23},
        "export_preset": "H.264, 1080p+, 48kHz, AAC",
    }


def _build_fix_plan(failed_checks: list[str]) -> list[str]:
    fix_map = {
        "compliance_ok": "Riskante Claims entfernen, Disclaimer ergaenzen, sensible Anleitung entschaerfen.",
        "clipping_ok": "Limiter Ceiling auf -1.0 dBTP setzen, Gain trimmen, Audio neu exportieren.",
        "peak_ok": "True-Peak mit Limiter korrigieren, Ziel <= -1 dB.",
        "lufs_ok": "Loudness auf -14 LUFS normalisieren.",
        "speech_ok": "Satzlaengen reduzieren, Fuellwoerter minimieren, Pausenmarker setzen.",
        "caption_pacing_ok": "Caption-Segmente splitten bis avg<=17 und max<=23.",
        "hook_ok": "Hook neu schreiben: Outcome zuerst, Kernsatz <14 Woerter.",
        "editing_ok": "Mehr Pattern Interrupts und lange Holds kuerzen.",
        "video_tech_ok": "Exportprofil, FPS und Audio-Samplerate auf Factory-Standard setzen.",
        "cta_ok": "Genau eine primaere CTA plus Link-Slot in Description/Pinned.",
    }
    priority = [
        "compliance_ok",
        "clipping_ok",
        "peak_ok",
        "lufs_ok",
        "speech_ok",
        "caption_pacing_ok",
        "hook_ok",
        "editing_ok",
        "video_tech_ok",
        "cta_ok",
    ]
    ordered = [k for k in priority if k in set(failed_checks)]
    return [fix_map[k] for k in ordered if k in fix_map]


def build_governor_sections(
    video_brief: dict[str, object],
    *,
    qa_metrics: dict[str, object] | None = None,
    include_qa_manifest: bool = True,
) -> dict[str, object]:
    brief = normalize_video_brief(video_brief)
    seed = f"{brief['topic_or_niche']}|{brief['video_length']}|{brief['goal']}|{brief['style']}"
    script_pkg = _build_script_package(brief, seed)
    voice_pkg = _build_voice_package(brief, script_pkg)
    visual_plan = _build_visual_plan(brief, script_pkg)
    recipe = _build_editing_audio_recipe()

    checks = {}
    failed_checks: list[str] = []
    if qa_metrics and isinstance(qa_metrics.get("checks"), dict):
        checks = dict(qa_metrics.get("checks", {}))
        failed_checks = [str(k) for k, v in checks.items() if not bool(v)]
    fix_plan = _build_fix_plan(failed_checks)

    packaging_metadata = build_metadata(
        str(brief["topic_or_niche"]),
        [{"start": 0.0, "end": 1.0, "text": "Hook"}],
        style="tech_authority" if str(brief["style"]) == "zinny_educational_clean" else str(brief["style"]),
    )
    title_candidates = [
        f"Variante {i + 1}: {_trim_title(title)}" for i, title in enumerate(packaging_metadata["title_suggestions"][:5])
    ]
    thumbnail_concepts = [
        "Konzept 1: Bold Outcome Text links, Gesichtsloses UI-Visual rechts.",
        "Konzept 2: Step-Label Overlay + kontrastierter Hintergrund, minimaler Text.",
        "Konzept 3: Vorher/Nachher Split-Komposition mit klarer Ergebniszeile.",
    ]

    short_summary = [
        f"Thema: {brief['topic_or_niche']}",
        f"Format: {brief['video_length']}, Sprache: DE, Ziel: {brief['goal']}",
        f"Risikostufe: {brief['risk_level']}, QA-Gates factory-first priorisiert.",
    ]
    short_summary.extend([f"Annahme: {x}" for x in list(brief.get("assumptions_used", []))[:3]])

    checklist = {
        "voice_intelligibility": bool(checks.get("speech_ok", True)),
        "no_robotic_cadence": bool(checks.get("speech_ok", True)),
        "captions_mobile_readable": bool(checks.get("caption_pacing_ok", True)),
        "hook_within_first_7s": bool(checks.get("hook_ok", True)),
        "no_clipping": bool(checks.get("clipping_ok", True)),
        "consistent_style": True,
    }

    sections = [
        {"title": "Kurzfassung (DE)", "content": short_summary},
        {"title": "Script Package", "content": script_pkg},
        {"title": "Voice Package", "content": voice_pkg},
        {"title": "Visual Plan", "content": visual_plan},
        {"title": "Editing + Audio Mastering Recipe", "content": recipe},
        {"title": "QC / DoD + Fix Plan Triggers", "content": {"checklist": checklist, "fix_plan": fix_plan}},
        {
            "title": "YouTube Packaging",
            "content": {
                "titles_de": title_candidates,
                "thumbnail_concepts": thumbnail_concepts,
                "chapters_required": str(brief["video_length"]) != "short_30_60s",
                "pinned_comment_cta": "Was ist dein naechster konkreter Schritt? Schreib ihn hier + nutze den Link in der Beschreibung.",
                "description_template": "Hook\nWertversprechen\nHaupt-CTA\n[LINK_1]\nOptionaler Zusatz-CTA bei sell/lead_magnet: [LINK_2]",
            },
        },
        {
            "title": "Next action options",
            "content": [
                "Video-Run mit aktuellem Brief starten.",
                "Nur QA-only auf letzten Run fahren.",
                "Titel/Thumbnail Varianten fuer Upload freigeben.",
            ],
        },
    ]

    qa_manifest = None
    if include_qa_manifest:
        qa_manifest = {
            "risk_level": brief["risk_level"],
            "gate_priority": [
                "compliance_ok",
                "clipping_ok",
                "peak_ok",
                "lufs_ok",
                "speech_ok",
                "caption_pacing_ok",
                "hook_ok",
                "editing_ok",
                "video_tech_ok",
                "cta_ok",
            ],
            "expected_targets": {
                "lufs": "-14 ±1",
                "true_peak_db_max": -1,
                "caption_avg_cps_max": 17,
                "caption_max_cps_max": 23,
            },
            "failed_checks": failed_checks,
            "fix_plan": fix_plan,
        }

    return {"brief": brief, "sections": sections, "qa_manifest": qa_manifest}


def render_governor_output(governor_payload: dict[str, object]) -> str:
    sections = governor_payload.get("sections", [])
    if not isinstance(sections, list):
        return ""
    out: list[str] = []
    for idx, section in enumerate(sections, start=1):
        if not isinstance(section, dict):
            continue
        title = str(section.get("title", "")).strip()
        content = section.get("content")
        out.append(f"{idx}) {title}")
        if isinstance(content, list):
            for item in content:
                out.append(f"- {item}")
        elif isinstance(content, dict):
            out.append(json.dumps(content, indent=2, ensure_ascii=False))
        else:
            out.append(str(content))
        out.append("")
    return "\n".join(out).rstrip() + "\n"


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
    pinned_comment_file = kit_dir / "pinned_comment.txt"

    title_file.write_text("\n".join(f"- {t}" for t in titles), encoding="utf-8")
    desc_file.write_text("\n\n---\n\n".join(str(d) for d in descriptions), encoding="utf-8")
    hashtags_file.write_text(" ".join(str(h) for h in hashtags), encoding="utf-8")
    chapters_file.write_text("\n".join(str(c) for c in chapters), encoding="utf-8")
    links_file.write_text("\n".join(str(link) for link in conversion_links), encoding="utf-8")
    cta_plan_file.write_text(json.dumps(cta_route_plan, indent=2, ensure_ascii=False), encoding="utf-8")
    primary_cta = str((metadata.get("cta_variants") or ["Nutze den Link in der Beschreibung."])[0])
    copy_variant = str(metadata.get("cta_copy_variant", "A")).strip().upper()
    if copy_variant not in {"A", "B"}:
        copy_variant = "A"
    primary_link = str((conversion_links or [""])[0]).strip()
    if copy_variant == "B":
        pinned_comment = f"Wenn du das jetzt umsetzen willst: {primary_cta}"
    else:
        pinned_comment = f"Dein nächster Schritt: {primary_cta}"
    if primary_link:
        pinned_comment = f"{pinned_comment}\n{primary_link}"
    pinned_comment_file.write_text(pinned_comment, encoding="utf-8")

    return {
        "dir": str(kit_dir),
        "title_candidates": str(title_file),
        "description": str(desc_file),
        "hashtags": str(hashtags_file),
        "chapters": str(chapters_file),
        "links": str(links_file),
        "cta_plan": str(cta_plan_file),
        "pinned_comment": str(pinned_comment_file),
    }
