import csv
import json
from pathlib import Path

import yaml


def validate_evidence():
    repo_root = Path(__file__).resolve().parent.parent
    manifest_path = repo_root / "docs" / "evidence" / "manifest.json"

    if not manifest_path.exists():
        print(f"FEHLER: manifest.json nicht gefunden unter {manifest_path}")
        return False

    with open(manifest_path, encoding="utf-8") as f:
        manifest = json.load(f)

    valid_evids = {entry["id"] for entry in manifest}
    errors = 0

    # 1. Check revenue_log.csv
    revenue_log = repo_root / "revenue" / "revenue_log.csv"
    if revenue_log.exists():
        with open(revenue_log, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for i, row in enumerate(reader):
                evid = row.get("Evidence_Link")
                if evid and evid not in valid_evids:
                    print(f"FEHLER: revenue_log.csv Zeile {i + 2} referenziert ungültige Evidence_ID: {evid}")
                    errors += 1

    # 2. Check offer_catalog.yml
    offer_catalog = repo_root / "revenue" / "offer_catalog.yml"
    if offer_catalog.exists():
        with open(offer_catalog, encoding="utf-8") as f:
            catalog = yaml.safe_load(f)
            if isinstance(catalog, dict) and "offers" in catalog:
                offers = catalog["offers"]
                if isinstance(offers, list):
                    for i, offer in enumerate(offers):
                        evid = offer.get("evidence")
                        if evid and evid not in valid_evids:
                            print(f"FEHLER: offer_catalog.yml Eintrag {i} referenziert ungültige Evidence_ID: {evid}")
                            errors += 1
                elif isinstance(offers, dict):
                    for offer_id, offer in offers.items():
                        evid = offer.get("evidence")
                        if evid and evid not in valid_evids:
                            print(
                                f"FEHLER: offer_catalog.yml offer '{offer_id}' referenziert ungültige Evidence_ID: {evid}"
                            )
                            errors += 1

    # 3. Check phase_registry.yml
    phase_registry = repo_root / "docs" / "ssot" / "phase_registry.yml"
    if phase_registry.exists():
        with open(phase_registry, encoding="utf-8") as f:
            phases_data = yaml.safe_load(f)
            if isinstance(phases_data, dict) and "phases" in phases_data:
                phases = phases_data["phases"]
                if isinstance(phases, list):
                    for i, phase in enumerate(phases):
                        evid_list = phase.get("evidence")
                        if evid_list:
                            # evidence can be a string or a list of strings
                            if isinstance(evid_list, str):
                                evid_list = [evid_list]
                            for evid in evid_list:
                                if evid.startswith("EVID-") and evid not in valid_evids:
                                    print(
                                        f"FEHLER: phase_registry.yml Phase '{phase.get('id', i)}' referenziert ungültige Evidence_ID: {evid}"
                                    )
                                    errors += 1

    if errors == 0:
        print("OK: Alle Evidence-Links sind valide und im Manifest vorhanden.")
        return True
    else:
        print(f"FEHLER: {errors} ungültige Evidence-Links gefunden.")
        return False


if __name__ == "__main__":
    validate_evidence()
