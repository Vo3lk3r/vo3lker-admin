from __future__ import annotations

import hashlib
import json
from pathlib import Path

from youtube_factory.styles import get_style_profile


def _pick_variant(candidates: list[str], seed: str) -> str:
    if not candidates:
        return ""
    digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()
    idx = int(digest[:8], 16) % len(candidates)
    return candidates[idx]


def _enforce_hook_strength(hook: str, style: str) -> str:
    strong_terms = ["warum", "fakt", "schock", "unglaublich", "klar", "jetzt", "wahrheit", "?"]
    lower = hook.lower()
    if any(term in lower for term in strong_terms):
        return hook
    if style == "tech_authority":
        return f"Fakt ist: {hook}"
    if style == "urban_impact":
        return f"Klare Ansage: {hook}"
    if style == "spiritual_deep":
        return f"Eine Frage, die alles verändert: {hook}"
    return f"Unglaublich, aber wahr: {hook}"


def generate_script(topic_text: str, style: str = "mystery_shock") -> tuple[str, list[dict[str, str]]]:
    topic_clean = " ".join(topic_text.split())
    s = get_style_profile(style)["script"]
    hook_templates = [f"{s['hook_prefix']} {{topic}}"]
    hook_templates.extend([str(x) for x in s.get("hook_templates", []) if str(x).strip()])
    hook_tpl = _pick_variant(hook_templates, f"{style}:{topic_clean}:hook")
    hook = _enforce_hook_strength(hook_tpl.format(topic=topic_clean), style=style)

    setup_variants = [str(s["setup"])]
    setup_variants.extend([str(x) for x in s.get("setup_variants", []) if str(x).strip()])
    setup = _pick_variant(setup_variants, f"{style}:{topic_clean}:setup")

    payoff_variants = [str(s["payoff"])]
    payoff_variants.extend([str(x) for x in s.get("payoff_variants", []) if str(x).strip()])
    payoff = _pick_variant(payoff_variants, f"{style}:{topic_clean}:payoff")

    cta_variants = [str(s["cta"])]
    cta_variants.extend([str(x) for x in s.get("cta_variants", []) if str(x).strip()])
    loop_cta = _pick_variant(cta_variants, f"{style}:{topic_clean}:cta")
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
