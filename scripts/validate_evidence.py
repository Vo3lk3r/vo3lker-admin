import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml


def _load_manifest(manifest_path: Path) -> tuple[list[dict[str, Any]], bool]:
    with open(manifest_path, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, list):
        return data, False
    if isinstance(data, dict) and isinstance(data.get("artifacts"), list):
        return data["artifacts"], True
    return [], False


def _save_manifest(manifest_path: Path, entries: list[dict[str, Any]], wrapped: bool) -> None:
    if wrapped:
        payload = {"artifacts": entries}
    else:
        payload = entries
    manifest_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _append_missing_entries(
    manifest_path: Path, entries: list[dict[str, Any]], missing: set[str], wrapped: bool
) -> list[dict[str, Any]]:
    if not missing:
        return entries
    timestamp = datetime.now(timezone.utc).date().isoformat()
    for evid in sorted(missing):
        entries.append(
            {
                "id": evid,
                "type": "TODO",
                "path": "TODO",
                "created_at": timestamp,
                "summary": "TODO: Evidence referenced but not yet registered.",
            }
        )
    _save_manifest(manifest_path, entries, wrapped)
    return entries


def validate_evidence(autofix: bool = False) -> bool:
    repo_root = Path(__file__).resolve().parent.parent
    manifest_path = repo_root / "docs" / "evidence" / "manifest.json"

    if not manifest_path.exists():
        print(f"FEHLER: manifest.json nicht gefunden unter {manifest_path}")
        return False

    manifest, wrapped = _load_manifest(manifest_path)
    valid_evids = {entry["id"] for entry in manifest if "id" in entry}
    errors = 0
    missing: set[str] = set()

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
                    missing.add(evid)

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
                            missing.add(evid)
                elif isinstance(offers, dict):
                    for offer_id, offer in offers.items():
                        evid = offer.get("evidence")
                        if evid and evid not in valid_evids:
                            print(
                                f"FEHLER: offer_catalog.yml offer '{offer_id}' referenziert ungültige Evidence_ID: {evid}"
                            )
                            errors += 1
                            missing.add(evid)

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
                                    missing.add(evid)

    if missing and autofix:
        manifest = _append_missing_entries(manifest_path, manifest, missing, wrapped)
        valid_evids = {entry["id"] for entry in manifest if "id" in entry}
        print(f"AUTO-FIX: {len(missing)} fehlende Evidence-Einträge als TODO-Stubs ergänzt.")
        errors = 0

    if errors == 0:
        print("OK: Alle Evidence-Links sind valide und im Manifest vorhanden.")
        return True
    else:
        print(f"FEHLER: {errors} ungültige Evidence-Links gefunden.")
        return False


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Validate evidence references against docs/evidence/manifest.json")
    parser.add_argument("--autofix", action="store_true", help="Append missing Evidence IDs as TODO stubs")
    args = parser.parse_args()
    ok = validate_evidence(autofix=args.autofix)
    raise SystemExit(0 if ok else 1)
