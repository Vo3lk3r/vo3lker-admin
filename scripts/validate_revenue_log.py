import argparse
import csv
from pathlib import Path

import yaml


def _load_taxonomy(schema_path: Path) -> tuple[set[str], set[str]]:
    if not schema_path.exists():
        return set(), set()
    data = yaml.safe_load(schema_path.read_text(encoding="utf-8")) or {}
    taxonomy = data.get("taxonomy", {}) if isinstance(data, dict) else {}
    sources = {str(s).strip().lower() for s in taxonomy.get("utm_source", [])}
    mediums = {str(m).strip().lower() for m in taxonomy.get("utm_medium", [])}
    return sources, mediums


def validate_revenue_log(normalize: bool = False, write: bool = False) -> bool:
    repo_root = Path(__file__).resolve().parent.parent
    log_path = repo_root / "revenue" / "revenue_log.csv"
    schema_path = repo_root / "revenue" / "kpi_schema.yml"

    if not log_path.exists():
        print(f"FEHLER: revenue_log.csv nicht gefunden unter {log_path}")
        return False

    sources, mediums = _load_taxonomy(schema_path)
    errors = 0
    paid_count = 0
    free_count = 0
    normalized_rows = []

    with log_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            print("FEHLER: revenue_log.csv hat keine Header.")
            return False
        fieldnames = reader.fieldnames

        for i, row in enumerate(reader, start=2):
            src = (row.get("UTM_Source") or "").strip()
            med = (row.get("UTM_Medium") or "").strip()
            amount_raw = (row.get("Amount") or "").strip()

            try:
                amount = float(amount_raw)
                if amount > 0:
                    paid_count += 1
                else:
                    free_count += 1
            except ValueError:
                print(f"FEHLER: revenue_log.csv Zeile {i} hat ungültigen Amount: {amount_raw}")
                errors += 1
                amount = 0.0

            if sources and src and src.lower() not in sources:
                print(f"FEHLER: UTM_Source unbekannt (Zeile {i}): {src}")
                errors += 1
            if mediums and med and med.lower() not in mediums:
                print(f"FEHLER: UTM_Medium unbekannt (Zeile {i}): {med}")
                errors += 1

            if normalize:
                if src:
                    row["UTM_Source"] = src.lower()
                if med:
                    row["UTM_Medium"] = med.lower()

            normalized_rows.append(row)

    print(f"INFO: Paid Transactions: {paid_count}, Free Conversions: {free_count}")

    if normalize and write and normalized_rows:
        with log_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(normalized_rows)
        print("AUTO-FIX: revenue_log.csv normalisiert.")

    if errors == 0:
        print("OK: revenue_log.csv validiert.")
        return True
    print(f"FEHLER: {errors} Validierungsfehler in revenue_log.csv.")
    return False


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Validate revenue_log.csv against revenue/kpi_schema.yml taxonomy")
    parser.add_argument("--normalize", action="store_true", help="Normalize UTM values to lowercase")
    parser.add_argument("--write", action="store_true", help="Write normalized values back to revenue_log.csv")
    args = parser.parse_args()
    ok = validate_revenue_log(normalize=args.normalize, write=args.write)
    raise SystemExit(0 if ok else 1)
