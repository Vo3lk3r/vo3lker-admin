from __future__ import annotations

from typing import Any


def run(context: dict[str, Any]) -> dict[str, Any]:
    research = context["research"]
    niche = research["niche"]
    language = str(context["config"].get("language", "de")).lower()

    if language != "de":
        raise ValueError("revenue_v1 currently supports language=de only")

    script = (
        f"# {niche}\n\n"
        "## Hook\n"
        "Viele Teams verlieren taeglich Stunden durch manuelle Aufgaben.\n\n"
        "## Problem\n"
        "Verteilte Tools, fehlende Standards und unsichere Prozesse verhindern konsistente Ergebnisse.\n\n"
        "## Loesung\n"
        "Ein lokaler, kontrollierter Workflow mit klaren Schritten fuer Research, Content und Packaging.\n\n"
        "## Outcome\n"
        "Mehr Geschwindigkeit, messbare Qualitaet und wiederholbare Revenue-Artefakte ohne externe Abhaengigkeiten.\n\n"
        "## CTA\n"
        "Nutze das System taeglich, vergleiche Ergebnisse und optimiere den naechsten Zyklus datenbasiert.\n"
    )

    titles = [
        f"{niche}: 7-Tage Content Sprint ohne Cloud",
        f"Von Chaos zu System: {niche} mit lokalem Pipeline-Setup",
        f"Mehr Revenue mit {niche}: Praxisplan fuer kleine Teams",
        f"{niche} Schritt fuer Schritt: Research zu Publish-ready in einem Lauf",
        f"Lokale Automatisierung fuer {niche}: schnell, sicher, reproduzierbar",
    ]

    descriptions = [
        "Diese Pipeline erzeugt aus einem Nischenfokus direkt verwertbare Content-Artefakte.",
        "Ohne Uploads und ohne Netzwerk: der komplette Ablauf bleibt lokal und nachvollziehbar.",
        "Ideal fuer Teams, die Geschwindigkeit und Compliance gleichzeitig brauchen.",
    ]

    hashtags = [
        "#Automatisierung",
        "#RevenueOps",
        "#ContentSystem",
        "#Produktivitaet",
        "#LokaleKI",
        "#Workflow",
        "#NoCloud",
        "#CreatorBusiness",
    ]

    context["safe_write_text"]("script_de.md", script)
    context["safe_write_json"]("titles.json", {"titles": titles})
    context["safe_write_json"]("descriptions.json", {"descriptions": descriptions})
    context["safe_write_text"]("hashtags.txt", "\n".join(hashtags) + "\n")

    return {
        "ok": True,
        "script_length": len(script),
        "titles_count": len(titles),
        "descriptions_count": len(descriptions),
        "hashtags_count": len(hashtags),
    }
