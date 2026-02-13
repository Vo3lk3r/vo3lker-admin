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


def _hook_score(hook: str) -> int:
    lower = hook.lower()
    score = 0
    strong_terms = ["warum", "fakt", "schock", "unglaublich", "klar", "jetzt", "wahrheit", "frage", "?"]
    if any(term in lower for term in strong_terms):
        score += 60
    if 20 <= len(hook) <= 120:
        score += 20
    if ":" in hook:
        score += 10
    if any(ch.isdigit() for ch in hook):
        score += 5
    if hook.endswith("?"):
        score += 5
    return min(100, score)


def _build_hook_candidates(
    topic_clean: str, style: str, profile: dict[str, object], hook_prefix_override: str | None = None
) -> list[str]:
    s = profile["script"]
    base_templates = []
    if hook_prefix_override and hook_prefix_override.strip():
        base_templates.append(f"{hook_prefix_override.strip()} {{topic}}")
    base_templates.append(f"{s['hook_prefix']} {{topic}}")
    base_templates.extend([str(x) for x in s.get("hook_templates", []) if str(x).strip()])
    generic_templates = [
        "Fakt ist: {topic}",
        "Warum {topic} jetzt entscheidet",
        "Die Wahrheit: {topic}",
        "Schockierend klar: {topic}",
        "Eine Frage, die alles ändert: {topic}",
    ]
    templates = base_templates + generic_templates
    candidates = []
    for tpl in templates:
        hook = _enforce_hook_strength(tpl.format(topic=topic_clean), style)
        candidates.append(hook)
    # Deduplicate while preserving order.
    out: list[str] = []
    seen: set[str] = set()
    for c in candidates:
        key = c.strip().lower()
        if key and key not in seen:
            seen.add(key)
            out.append(c)
    return out


def generate_script(
    topic_text: str, style: str = "mystery_shock", hook_prefix_override: str | None = None
) -> tuple[str, list[dict[str, str]]]:
    topic_clean = " ".join(topic_text.split())
    profile = get_style_profile(style)
    s = profile["script"]
    hook_candidates = _build_hook_candidates(topic_clean, style, profile, hook_prefix_override=hook_prefix_override)
    top_hooks = sorted(hook_candidates, key=_hook_score, reverse=True)[:8]
    hook = _pick_variant(top_hooks, f"{style}:{topic_clean}:hook")
    if hook_prefix_override and hook_prefix_override.strip():
        forced_prefix = hook_prefix_override.strip()
        if not hook.lower().startswith(forced_prefix.lower()):
            hook = f"{forced_prefix} {topic_clean}"

    setup_variants = [str(s["setup"])]
    setup_variants.extend([str(x) for x in s.get("setup_variants", []) if str(x).strip()])
    setup = _pick_variant(setup_variants, f"{style}:{topic_clean}:setup")

    payoff_variants = [str(s["payoff"])]
    payoff_variants.extend([str(x) for x in s.get("payoff_variants", []) if str(x).strip()])
    payoff = _pick_variant(payoff_variants, f"{style}:{topic_clean}:payoff")

    cta_variants = [str(s["cta"])]
    cta_variants.extend([str(x) for x in s.get("cta_variants", []) if str(x).strip()])
    loop_cta = _pick_variant(cta_variants, f"{style}:{topic_clean}:cta")

    context_line = f"Das Problem ist klar: Ohne System wird {topic_clean} zum Chaos."
    payoff_line = f"Die Loesung ist ein klarer Schritt-fuer-Schritt Prozess fuer {topic_clean}."
    cta_line = f"Naechster Schritt: Link in der Beschreibung und im Kommentar nutzen."
    cliffhanger_line = "Im naechsten Teil siehst du, wie du das in 24 Stunden messbar machst."

    def _ensure_sentence(line: str) -> str:
        txt = line.strip()
        if not txt:
            return txt
        if txt[-1] not in ".!?":
            return txt + "."
        return txt

    lines = [
        _ensure_sentence(hook),
        _ensure_sentence(setup),
        _ensure_sentence(context_line),
        _ensure_sentence(payoff),
        _ensure_sentence(payoff_line),
        _ensure_sentence(loop_cta),
        _ensure_sentence(cta_line),
        _ensure_sentence(cliffhanger_line),
    ]
    script = "\n".join(lines)
    chapters = [
        {"title": "Hook", "text": hook},
        {"title": "Setup", "text": setup},
        {"title": "Context", "text": context_line},
        {"title": "Payoff", "text": payoff_line},
        {"title": "CTA", "text": cta_line},
        {"title": "Cliffhanger", "text": cliffhanger_line},
    ]
    return script, chapters


def write_script_and_chapters(
    script_path: Path, chapters_path: Path, script: str, chapters: list[dict[str, str]]
) -> None:
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text(script, encoding="utf-8")
    chapters_path.write_text(json.dumps(chapters, indent=2, ensure_ascii=False), encoding="utf-8")
