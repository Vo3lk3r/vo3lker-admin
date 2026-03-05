from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def run(context: dict[str, Any]) -> dict[str, Any]:
    config = context["config"]
    run_dir: Path = context["run_dir"]

    niche_value = str(config.get("niche", "auto")).strip().lower()
    options = [
        "KI-Produktivitaet fuer Selbststaendige",
        "No-Code Automatisierung fuer kleine Teams",
        "Lokale Datensouveraenitaet fuer Creator",
        "Effiziente Content-Systeme ohne Cloud",
    ]
    if niche_value == "auto":
        index = datetime.now(timezone.utc).day % len(options)
        niche = options[index]
    else:
        niche = niche_value

    keywords = [
        niche.split(" ")[0].lower(),
        "workflow",
        "effizienz",
        "monetarisierung",
        "lokal",
    ]

    research = {
        "niche": niche,
        "keywords": keywords,
        "trend_hypothese": "Steigende Nachfrage nach lokal ausfuehrbaren Automations-Blueprints.",
        "zielgruppe": "Solo-Founder, Agenturen und Ops-Teams mit Compliance-Anforderungen.",
        "angle": "Schneller Output ohne externe Abhaengigkeiten.",
    }

    output = run_dir / "research.json"
    context["safe_write_json"]("research.json", research)
    return {"ok": True, "file": str(output), "research": research}
