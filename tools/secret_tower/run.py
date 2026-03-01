#!/usr/bin/env python
"""Secret Tower CLI."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.healthchecks import run_health_checks, write_health_json  # noqa: E402
from src.inventory import build_inventory, load_json, write_inventory_json  # noqa: E402
from src.reporting import (  # noqa: E402
    write_key_health_md,
    write_key_inventory_md,
    write_top_high_risk_json,
    write_top_high_risk_md,
)
from src.scanner import scan_paths  # noqa: E402
from src.utils import mask_secret, sha256_fingerprint  # noqa: E402

OUT_DIR = BASE_DIR / "out"
INVENTORY_JSON = OUT_DIR / "key_inventory.json"
HEALTH_JSON = OUT_DIR / "key_health.json"
INVENTORY_MD = OUT_DIR / "KEY_INVENTORY.md"
HEALTH_MD = OUT_DIR / "KEY_HEALTH_REPORT.md"
TOP_HIGH_JSON = OUT_DIR / "top50_high_risk.json"
TOP_HIGH_MD = OUT_DIR / "TOP50_HIGH_RISK.md"


def repo_root_default() -> Path:
    return BASE_DIR.parent.parent


def _on_off_to_bool(value: str) -> bool:
    return str(value).strip().lower() == "on"


def cmd_scan(args: argparse.Namespace) -> int:
    repo_root = Path(args.repo_root).resolve()
    extra_paths = [str(Path(p).resolve()) for p in (args.extra or [])]

    findings = scan_paths(
        repo_root=str(repo_root),
        extra_paths=extra_paths,
        max_file_size_mb=args.max_file_size_mb,
        include_lockfiles=_on_off_to_bool(args.include_lockfiles),
        include_minified=_on_off_to_bool(args.include_minified),
        include_generated_artifacts=_on_off_to_bool(args.include_generated_artifacts),
    )
    inventory = build_inventory(repo_root=str(repo_root), extra_paths=extra_paths, findings=findings)

    write_inventory_json(inventory, str(INVENTORY_JSON))
    write_key_inventory_md(inventory, str(INVENTORY_MD))

    high = inventory.get("summary", {}).get("high_risk", 0)
    total = inventory.get("summary", {}).get("total_findings", 0)

    print(f"Scan abgeschlossen. Funde: {total}, Hochrisiko: {high}")
    print(f"JSON: {INVENTORY_JSON}")
    print(f"MD:   {INVENTORY_MD}")

    if high > args.high_risk_threshold:
        print(
            f"Sicherheits-Gate aktiv: Hochrisiko-Funde ({high}) > Schwellwert ({args.high_risk_threshold}). Exit 2."
        )
        return 2
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    result = run_health_checks(network_mode=args.network)
    write_health_json(result, str(HEALTH_JSON))
    write_key_health_md(result, str(HEALTH_MD))

    summary = result.get("summary", {})
    print(
        "Health-Check abgeschlossen. "
        f"ok={summary.get('ok', 0)} warn={summary.get('warn', 0)} "
        f"fail={summary.get('fail', 0)} skip={summary.get('skip', 0)}"
    )
    print(f"JSON: {HEALTH_JSON}")
    print(f"MD:   {HEALTH_MD}")
    return 0


def cmd_report(_: argparse.Namespace) -> int:
    if INVENTORY_JSON.exists():
        inventory = load_json(str(INVENTORY_JSON))
        write_key_inventory_md(inventory, str(INVENTORY_MD))
        print(f"Inventory-Report aktualisiert: {INVENTORY_MD}")
    else:
        print(f"Kein Inventory-JSON gefunden: {INVENTORY_JSON}")

    if HEALTH_JSON.exists():
        health = load_json(str(HEALTH_JSON))
        write_key_health_md(health, str(HEALTH_MD))
        print(f"Health-Report aktualisiert: {HEALTH_MD}")
    else:
        print(f"Kein Health-JSON gefunden: {HEALTH_JSON}")
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    if not INVENTORY_JSON.exists():
        print(f"Kein Inventory-JSON gefunden: {INVENTORY_JSON}")
        return 1

    inventory = load_json(str(INVENTORY_JSON))
    findings = inventory.get("findings", [])

    kind_priority = {
        "private_key": 0,
        "refresh_token": 1,
        "oauth_client_secret": 2,
        "api_key": 3,
        "jwt": 4,
        "unknown": 5,
    }

    high_rows = [f for f in findings if f.get("risk") == "high"]
    high_rows.sort(
        key=lambda f: (
            -float(f.get("confidence", 0.0)),
            kind_priority.get(str(f.get("kind", "unknown")), 99),
            str(f.get("service_guess", "unknown")),
            str(f.get("file", "")),
            int(f.get("line", 0)),
        )
    )

    selected = high_rows[: int(args.top)]
    include_masked = _on_off_to_bool(args.include_masked)

    export_rows: list[dict] = []
    for row in selected:
        item = {
            "kind": row.get("kind", "unknown"),
            "service_guess": row.get("service_guess", "unknown"),
            "file": row.get("file", ""),
            "line": int(row.get("line", 0)),
            "confidence": float(row.get("confidence", 0.0)),
            "risk": row.get("risk", "high"),
            "context_hint": row.get("context_hint", ""),
        }
        if include_masked:
            item["masked"] = row.get("masked", "")
        export_rows.append(item)

    write_top_high_risk_json(export_rows, str(TOP_HIGH_JSON))
    write_top_high_risk_md(export_rows, str(TOP_HIGH_MD), include_masked=include_masked)

    print(f"Export abgeschlossen. Einträge: {len(export_rows)}")
    print(f"JSON: {TOP_HIGH_JSON}")
    print(f"MD:   {TOP_HIGH_MD}")
    return 0


def cmd_redact_test(_: argparse.Namespace) -> int:
    samples = [
        "sk-example-not-a-real-key-value",
        "12345:telegram-example-not-a-real-token",
        "AIza-example-not-a-real-key-value",
        "jwt-example-header.payload.signature",
    ]

    print("Redact-Test (keine echten Secrets):")
    for s in samples:
        masked = mask_secret(s)
        fp = sha256_fingerprint(s)
        print(f"- sample: {masked} | fp: {fp}")

        assert s not in masked
        assert "…" in masked or masked == "…masked…"

    print("Self-Check OK: Maskierung und Fingerprint funktionieren.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Secret Tower CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_scan = sub.add_parser("scan", help="Scannt Scope und erstellt Inventory")
    p_scan.add_argument("--repo-root", default=str(repo_root_default()), help="Repo-Root (Default: aktuelles Repo)")
    p_scan.add_argument("--extra", action="append", help="Zusatzpfad (explizit), mehrfach nutzbar")
    p_scan.add_argument("--max-file-size-mb", type=int, default=5, help="Maximale Dateigröße pro Scan-Datei")
    p_scan.add_argument("--include-lockfiles", choices=["on", "off"], default="off", help="Lockfiles scannen")
    p_scan.add_argument("--include-minified", choices=["on", "off"], default="off", help="Minified-Dateien scannen")
    p_scan.add_argument(
        "--include-generated-artifacts",
        choices=["on", "off"],
        default="off",
        help="Generierte Artefakte (out/reports/quarantine) mitscannen",
    )
    p_scan.add_argument(
        "--high-risk-threshold",
        type=int,
        default=50,
        help="Exit 2, wenn Hochrisiko-Funde über diesem Schwellwert liegen",
    )
    p_scan.set_defaults(func=cmd_scan)

    p_check = sub.add_parser("check", help="Health-Checks per ENV-Variablen")
    p_check.add_argument("--network", choices=["off", "on"], default="off", help="Netzwerk-Checks aktivieren/deaktivieren")
    p_check.set_defaults(func=cmd_check)

    p_report = sub.add_parser("report", help="Generiert Markdown-Reports aus vorhandenen JSON-Dateien")
    p_report.set_defaults(func=cmd_report)

    p_export = sub.add_parser("export", help="Exportiert priorisierte Hochrisiko-Triage")
    p_export.add_argument("--top", type=int, default=50, help="Anzahl Top-Einträge")
    p_export.add_argument("--include-masked", choices=["on", "off"], default="off", help="Masked-Werte im Export aufnehmen")
    p_export.set_defaults(func=cmd_export)

    p_redact = sub.add_parser("redact-test", help="Demonstriert Maskierung + Self-Check")
    p_redact.set_defaults(func=cmd_redact_test)

    return parser


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    parser = build_parser()
    args = parser.parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
