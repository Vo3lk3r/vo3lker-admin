#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

FORBIDDEN_PHRASES = [
    "garantiert",
    "schnell reich",
    "ohne aufwand",
    "passives einkommen über nacht",
]


def sanitize_title(topic: str) -> str:
    title = topic.strip().replace("\n", " ")
    while "  " in title:
        title = title.replace("  ", " ")
    return title


def build_script(topic: str, audience: str) -> str:
    title = sanitize_title(topic)
    lines = [
        f"# Script Auto (DE) – {title}",
        "Status: READY_FOR_REVIEW",
        "Modus: SAFE MODE (nicht veröffentlichen)",
        "",
        "## Hook (0:00-0:20)",
        f"\"Wenn du beim Thema '{title}' festhängst, zeige ich dir heute einen klaren Einstiegsweg für {audience}.\"",
        "",
        "## Kontext (0:20-0:45)",
        '"Kein Schnell-reich-Ansatz. Fokus ist ein realistischer, wiederholbarer Prozess."',
        "",
        "## Kernteil – 3 Schritte (0:45-5:30)",
        "Schritt 1: Ziel und Output in einem Satz definieren.",
        "Schritt 2: Vorgehen in kleine umsetzbare Schritte teilen.",
        "Schritt 3: Ergebnis prüfen und gezielt nachschärfen.",
        "",
        "## Praxisbeispiel (5:30-6:45)",
        f"\"Ich zeige das am Beispiel '{title}' mit einem einfachen Ablauf, den du direkt anwenden kannst.\"",
        "",
        "## CTA (6:45-7:15)",
        '"Wenn du die Vorlage möchtest, findest du den Hinweis in der Beschreibung. Affiliate-Hinweise sind transparent gekennzeichnet."',
        "",
        "## Beschreibung (Entwurf)",
        f"Heute geht es um: {title}",
        "- Problem klar machen",
        "- 3 konkrete Schritte umsetzen",
        "- Ergebnis realistisch bewerten",
        "",
        "Ressource des Tages:",
        "[AFFILIATE_LINK]",
        "",
        "Hinweis: Dies ist ggf. ein Affiliate-Link. Bei Kauf kann ich eine Provision erhalten.",
        "Keine Einkommensgarantie. Ergebnisse hängen von Umsetzung, Erfahrung und Markt ab.",
        "",
        "## Compliance-Notizen",
        "- Keine Einkommensversprechen",
        "- Keine Zeit-/Umsatzgarantien",
        "- Transparenter Affiliate-Hinweis enthalten",
    ]
    return "\n".join(lines) + "\n"


def validate_content(content: str) -> list[str]:
    findings: list[str] = []
    lowered = content.lower()
    for phrase in FORBIDDEN_PHRASES:
        if phrase in lowered:
            findings.append(f"Verbotene Formulierung gefunden: {phrase}")
    if "[AFFILIATE_LINK]" not in content:
        findings.append("Platzhalter [AFFILIATE_LINK] fehlt.")
    if "Keine Einkommensgarantie." not in content:
        findings.append("Pflicht-Disclaimer fehlt.")
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description="Erstellt SAFE-MODE Video-Skript aus Topic.")
    parser.add_argument("--topic", required=True, help="Videothema")
    parser.add_argument("--audience", default="Einsteiger", help="Zielgruppe")
    parser.add_argument(
        "--out",
        default="docs/revenue_engine/drafts/SCRIPT_AUTO_DE.md",
        help="Ausgabepfad",
    )
    args = parser.parse_args()

    script = build_script(args.topic, args.audience)
    findings = validate_content(script)
    if findings:
        print("BLOCKIERT: Compliance-Gate fehlgeschlagen")
        for finding in findings:
            print(f"- {finding}")
        return 2

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(script, encoding="utf-8")
    print(str(out_path))
    print("Nächste Schritte:")
    print("1) Script manuell reviewen")
    print("2) REVIEW_CHECKLIST_DE.md abhaken")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
