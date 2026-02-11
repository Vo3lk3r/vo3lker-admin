from __future__ import annotations

from typing import Any

STYLE_PROFILES: dict[str, dict[str, Any]] = {
    "mystery_shock": {
        "script": {
            "hook_prefix": "Unglaublich, aber wahr:",
            "setup": "Die meisten sehen nur die Oberfläche. Der eigentliche Hebel liegt tiefer.",
            "payoff": "Wenn du den Kernmechanismus erkennst, wird aus Chaos ein klarer Vorteil.",
            "cta": "Schreib dir den Ablauf in 3 Schritte auf und teste ihn heute direkt.",
        },
        "visual": {
            "bg_top": (8, 10, 18),
            "bg_bottom": (36, 12, 20),
            "bar_base": (68, 46, 52),
            "bar_fill": (255, 70, 70),
            "text": (250, 244, 240),
        },
        "thumbnail": {
            "headline": "VERBORGENE WAHRHEIT",
            "accent": (255, 70, 70),
            "text": (255, 240, 235),
        },
    },
    "spiritual_deep": {
        "script": {
            "hook_prefix": "Eine Frage, die alles verändert:",
            "setup": "Oft suchen wir Antworten im Außen, obwohl die Richtung im Inneren beginnt.",
            "payoff": "Mit Ruhe, Klarheit und Struktur wird jeder Schritt bewusster und kraftvoller.",
            "cta": "Nimm dir heute 10 Minuten Stille und plane danach deinen nächsten klaren Schritt.",
        },
        "visual": {
            "bg_top": (18, 22, 28),
            "bg_bottom": (40, 54, 66),
            "bar_base": (78, 92, 104),
            "bar_fill": (130, 186, 160),
            "text": (237, 245, 248),
        },
        "thumbnail": {
            "headline": "TIEFE ERKENNTNIS",
            "accent": (130, 186, 160),
            "text": (236, 246, 242),
        },
    },
    "urban_impact": {
        "script": {
            "hook_prefix": "Klare Ansage:",
            "setup": "Ausreden kosten Zeit. Nur harte Prioritäten bringen echte Bewegung.",
            "payoff": "Wenn du Fokus brutal vereinfachst, liefern deine Tage sichtbar bessere Resultate.",
            "cta": "Setz jetzt eine harte Priorität und zieh sie ohne Ablenkung bis Ende durch.",
        },
        "visual": {
            "bg_top": (16, 16, 16),
            "bg_bottom": (40, 40, 40),
            "bar_base": (65, 65, 65),
            "bar_fill": (245, 189, 64),
            "text": (252, 252, 248),
        },
        "thumbnail": {
            "headline": "KEINE AUSREDEN",
            "accent": (245, 189, 64),
            "text": (255, 252, 240),
        },
    },
    "tech_authority": {
        "script": {
            "hook_prefix": "Fakt ist:",
            "setup": "Im KI-Bereich gewinnen nicht die Lautesten, sondern die mit klarem System und belastbaren Methoden.",
            "payoff": "Wer heute die richtigen KI-Skills trainiert, baut sich bis 2026 einen realen Vorsprung auf.",
            "cta": "Wähle einen Skill, übe ihn 30 Minuten täglich und tracke deinen Fortschritt messbar.",
        },
        "visual": {
            "bg_top": (12, 16, 26),
            "bg_bottom": (22, 44, 74),
            "bar_base": (44, 70, 100),
            "bar_fill": (96, 180, 255),
            "text": (236, 245, 255),
        },
        "thumbnail": {
            "headline": "KI KLARHEIT",
            "accent": (96, 180, 255),
            "text": (236, 245, 255),
        },
    },
}


def get_style_profile(style: str) -> dict[str, Any]:
    if style not in STYLE_PROFILES:
        raise ValueError(f"Unsupported style: {style}")
    return STYLE_PROFILES[style]
