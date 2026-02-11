from __future__ import annotations

import json
from pathlib import Path


def generate_script(topic_text: str) -> tuple[str, list[dict[str, str]]]:
    topic_clean = " ".join(topic_text.split())
    hook = f"Stopp kurz: {topic_clean} entscheidet, ob du täglich Zeit verlierst."
    setup = "Viele optimieren Tools, aber ignorieren den Ablauf. Genau dort verbrennt der Tag."
    payoff = "Wenn dein Prozess klar ist, werden Entscheidungen schneller, Fehler seltener und Ergebnisse messbar."
    loop_cta = "Teste heute einen festen Ablauf für 24 Stunden und vergleiche deine echte Arbeitszeit."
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
