from __future__ import annotations

import argparse
import hashlib
import logging
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

from .config import project_root, resolve_ssot_root
from .ssot_csv import append_row, ensure_register, read_schema_required

logger = logging.getLogger(__name__)


def _now_iso_seconds() -> str:
    return datetime.now().replace(microsecond=0).isoformat()


def _parse_date_yyyy_mm_dd(value: str) -> str:
    value = (value or "").strip()
    if not value:
        raise ValueError("date must be non-empty")
    # Minimal validation; schema enforces pattern.
    parts = value.split("-")
    if len(parts) != 3 or any(not p.isdigit() for p in parts):
        raise ValueError("date must be YYYY-MM-DD")
    if len(parts[0]) != 4 or len(parts[1]) != 2 or len(parts[2]) != 2:
        raise ValueError("date must be YYYY-MM-DD")
    return value


def _parse_amount_eur(value: str) -> str:
    try:
        d = Decimal((value or "").strip())
    except InvalidOperation:
        raise ValueError(f"invalid amount: {value!r}")
    d = d.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return format(d, "f")


def _short_hash(parts: list[str]) -> str:
    canonical = "|".join([p.strip() for p in parts])
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:8]


def _resolve_schema_path(repo_root: Path, ssot_root: Path, stem: str) -> Path:
    candidate = (ssot_root / "schemas" / f"{stem}.schema.json").resolve()
    if candidate.exists():
        return candidate
    return (repo_root / "01_SYSTEM" / "schemas" / f"{stem}.schema.json").resolve()


def add_finance(
    *,
    ssot_root: Path,
    finance_type: str,
    effective_date: str,
    category: str,
    amount_eur: str,
    counterparty: str,
    memo: str,
    source_ref: str,
    artifact_path: str,
    upsert: bool,
) -> tuple[str, Path, bool]:
    repo_root = project_root()
    ssot_root = ssot_root.resolve()

    schema_path = _resolve_schema_path(repo_root, ssot_root, "finances")
    required = read_schema_required(schema_path=schema_path)

    ensure_register(ssot_root=ssot_root, name="finances", header_list=required)

    yyyymmdd = effective_date.replace("-", "")
    finance_id = f"fin_{yyyymmdd}_{_short_hash([finance_type, effective_date, category, amount_eur, counterparty, memo, source_ref, artifact_path])}"

    row = {
        "finance_id": finance_id,
        "created_at": _now_iso_seconds(),
        "effective_date": effective_date,
        "type": finance_type,
        "category": category,
        "amount_eur": amount_eur,
        "counterparty": counterparty,
        "memo": memo,
        "source_ref": source_ref,
        "artifact_path": artifact_path,
        "status": "new",
    }

    csv_path, _pk, wrote = append_row(ssot_root=ssot_root, name="finances", row_dict=row, upsert=upsert)
    return finance_id, csv_path, wrote


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m src.finance", description="SSOT finance register helper")
    p.add_argument("--ssot-root", default=None, help="SSOT root path (default: auto)")

    sub = p.add_subparsers(dest="cmd", required=True)

    add = sub.add_parser("add", help="Append a finance entry")
    add.add_argument("--type", required=True, choices=["income", "expense"])  # noqa: A003
    add.add_argument("--date", required=True, help="Effective date (YYYY-MM-DD)")
    add.add_argument("--category", required=True)
    add.add_argument("--amount", required=True, help="Amount in EUR (e.g. 12.34)")
    add.add_argument("--counterparty", default="")
    add.add_argument("--memo", required=True)
    add.add_argument("--source", required=True, help="source_ref (message_id or manual)")
    add.add_argument("--artifact-path", default="")
    add.add_argument("--upsert", action="store_true", help="Upsert when finance_id already exists")

    return p


def main() -> int:
    args = build_parser().parse_args()

    repo_root = project_root()
    ssot_root = resolve_ssot_root(repo_root, args.ssot_root)

    if args.cmd == "add":
        effective_date = _parse_date_yyyy_mm_dd(args.date)
        amount_eur = _parse_amount_eur(args.amount)

        finance_id, csv_path, wrote = add_finance(
            ssot_root=ssot_root,
            finance_type=args.type,
            effective_date=effective_date,
            category=str(args.category),
            amount_eur=amount_eur,
            counterparty=str(args.counterparty),
            memo=str(args.memo),
            source_ref=str(args.source),
            artifact_path=str(args.artifact_path),
            upsert=bool(args.upsert),
        )

        status = "upserted" if (wrote and args.upsert) else ("written" if wrote else "skipped")
        logger.info("[OK] %s: %s -> %s", status, finance_id, csv_path)
        return 0

    raise SystemExit(f"unknown command: {args.cmd}")


if __name__ == "__main__":
    raise SystemExit(main())
