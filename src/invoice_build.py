from __future__ import annotations

import argparse
import csv
import json
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from .config import project_root, resolve_ssot_root
from .evidence import write_manifest_for_primary
from .paths import to_rel
from .ssot_csv import read_schema_required, update_row_by_pk


@dataclass(frozen=True)
class InvoiceBuildResult:
    invoice_id: str
    pdf_path: Path
    manifest_json: Path
    manifest_sha256: Path


def _resolve_schema_path(repo_root: Path, ssot_root: Path, stem: str) -> Path:
    candidate = (ssot_root / "schemas" / f"{stem}.schema.json").resolve()
    if candidate.exists():
        return candidate
    return (repo_root / "01_SYSTEM" / "schemas" / f"{stem}.schema.json").resolve()


def _parse_decimal(value: str, *, field: str) -> Decimal:
    try:
        return Decimal((value or "").strip())
    except InvalidOperation as e:
        raise ValueError(f"Invalid decimal for {field}: {value!r}") from e


def _money_2(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _read_invoice_row(*, ssot_root: Path, invoice_id: str) -> dict[str, str]:
    invoices_csv = (ssot_root / "registers" / "invoices.csv").resolve()
    if not invoices_csv.exists():
        raise FileNotFoundError(f"Missing invoices.csv: {invoices_csv}")

    with invoices_csv.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        if not fieldnames:
            raise ValueError(f"Empty invoices.csv header: {invoices_csv}")
        for r in reader:
            if (r.get("invoice_id") or "").strip() == invoice_id:
                return dict(r)

    raise ValueError(f"invoice_id not found in invoices.csv: {invoice_id}")


def _validate_line_items_json(raw: str) -> list[dict[str, object]]:
    try:
        payload = json.loads(raw)
    except Exception as e:
        raise ValueError(f"line_items_json is not valid JSON: {e}") from e

    if not isinstance(payload, list):
        raise ValueError("line_items_json must be a JSON list")

    items: list[dict[str, object]] = []

    def _is_number(value: object) -> bool:
        return isinstance(value, int | float) and not isinstance(value, bool)

    for i, item in enumerate(payload):
        if not isinstance(item, dict):
            raise ValueError(f"line_items_json[{i}] must be an object")

        desc = item.get("desc")
        qty = item.get("qty")
        unit = item.get("unit_price_eur")

        if not isinstance(desc, str) or not desc.strip():
            raise ValueError(f"line_items_json[{i}].desc must be a non-empty string")
        if not _is_number(qty):
            raise ValueError(f"line_items_json[{i}].qty must be a number")
        if isinstance(unit, bool):
            raise ValueError(f"line_items_json[{i}].unit_price_eur must be a number")
        if not isinstance(unit, int | float | str):
            raise ValueError(f"line_items_json[{i}].unit_price_eur must be a number")

        items.append({"desc": desc, "qty": qty, "unit_price_eur": unit})

    return items


def build_invoice(*, invoice_id: str, ssot_root: Path, out_dir: Path) -> InvoiceBuildResult:
    repo_root = project_root()
    ssot_root = ssot_root.resolve()
    out_dir = out_dir.resolve()

    schema_path = _resolve_schema_path(repo_root, ssot_root, "invoices")
    required = read_schema_required(schema_path=schema_path)

    row = _read_invoice_row(ssot_root=ssot_root, invoice_id=invoice_id)

    missing_cols = [c for c in required if c not in row]
    if missing_cols:
        raise ValueError(f"Invoice row missing required columns: {missing_cols}")

    items_raw = (row.get("line_items_json") or "").strip()
    items = _validate_line_items_json(items_raw)

    computed_subtotal = Decimal("0")
    lines: list[tuple[str, Decimal, Decimal, Decimal]] = []
    for it in items:
        desc = str(it["desc"])
        qty = Decimal(str(it["qty"]))
        unit_price = Decimal(str(it["unit_price_eur"]))
        line_total = _money_2(qty * unit_price)
        lines.append((desc, qty, _money_2(unit_price), line_total))
        computed_subtotal += line_total
    computed_subtotal = _money_2(computed_subtotal)

    subtotal = _money_2(_parse_decimal(row.get("subtotal_eur") or "", field="subtotal_eur"))
    vat_rate = _parse_decimal(row.get("vat_rate") or "", field="vat_rate")
    vat_amount = _money_2(_parse_decimal(row.get("vat_amount_eur") or "", field="vat_amount_eur"))
    total = _money_2(_parse_decimal(row.get("total_eur") or "", field="total_eur"))

    expected_vat = _money_2(subtotal * vat_rate)
    expected_total = _money_2(subtotal + expected_vat)

    def _close(a: Decimal, b: Decimal) -> bool:
        return abs(a - b) <= Decimal("0.01")

    if not _close(subtotal, computed_subtotal):
        raise ValueError(f"subtotal_eur mismatch: row={subtotal} computed={computed_subtotal}")
    if not _close(vat_amount, expected_vat):
        raise ValueError(f"vat_amount_eur mismatch: row={vat_amount} computed={expected_vat}")
    if not _close(total, expected_total):
        raise ValueError(f"total_eur mismatch: row={total} computed={expected_total}")

    invoice_dir = (out_dir / "invoices" / invoice_id).resolve()
    invoice_dir.mkdir(parents=True, exist_ok=True)

    pdf_path = (invoice_dir / "invoice.pdf").resolve()

    c = canvas.Canvas(str(pdf_path), pagesize=A4)
    width, height = A4

    c.setTitle(f"Invoice {invoice_id}")

    x_left = 20 * mm
    y = height - 20 * mm

    c.setFont("Helvetica-Bold", 16)
    c.drawString(x_left, y, "INVOICE")

    c.setFont("Helvetica", 10)
    y -= 8 * mm
    c.drawString(x_left, y, f"Invoice ID: {invoice_id}")
    y -= 5 * mm
    c.drawString(x_left, y, f"Invoice date: {row.get('invoice_date')}")
    y -= 5 * mm
    c.drawString(x_left, y, f"Due date: {row.get('due_date')}")

    y -= 10 * mm
    c.setFont("Helvetica-Bold", 11)
    c.drawString(x_left, y, "Seller")
    c.setFont("Helvetica", 10)
    y -= 5 * mm
    c.drawString(x_left, y, str(row.get("seller_name") or ""))
    y -= 4 * mm
    for line in str(row.get("seller_address") or "").splitlines():
        c.drawString(x_left, y, line)
        y -= 4 * mm

    y -= 6 * mm
    c.setFont("Helvetica-Bold", 11)
    c.drawString(x_left, y, "Buyer")
    c.setFont("Helvetica", 10)
    y -= 5 * mm
    c.drawString(x_left, y, str(row.get("buyer_name") or ""))
    y -= 4 * mm
    for line in str(row.get("buyer_address") or "").splitlines():
        c.drawString(x_left, y, line)
        y -= 4 * mm

    y -= 8 * mm
    c.setFont("Helvetica-Bold", 10)
    c.drawString(x_left, y, "Description")
    c.drawString(x_left + 105 * mm, y, "Qty")
    c.drawString(x_left + 125 * mm, y, "Unit")
    c.drawString(x_left + 155 * mm, y, "Total")
    y -= 2 * mm
    c.line(x_left, y, width - 20 * mm, y)
    y -= 6 * mm

    c.setFont("Helvetica", 10)
    for desc, qty, unit, line_total in lines:
        if y < 40 * mm:
            c.showPage()
            y = height - 20 * mm
            c.setFont("Helvetica", 10)

        c.drawString(x_left, y, desc[:60])
        c.drawRightString(x_left + 120 * mm, y, f"{qty}")
        c.drawRightString(x_left + 150 * mm, y, f"{unit:.2f}")
        c.drawRightString(width - 20 * mm, y, f"{line_total:.2f}")
        y -= 6 * mm

    y -= 2 * mm
    c.line(x_left, y, width - 20 * mm, y)
    y -= 8 * mm

    currency = (row.get("currency") or "EUR").strip() or "EUR"
    c.setFont("Helvetica-Bold", 10)
    c.drawRightString(width - 20 * mm, y, f"Subtotal: {subtotal:.2f} {currency}")
    y -= 6 * mm
    c.drawRightString(width - 20 * mm, y, f"VAT ({vat_rate * 100:.0f}%): {vat_amount:.2f} {currency}")
    y -= 6 * mm
    c.drawRightString(width - 20 * mm, y, f"Total: {total:.2f} {currency}")

    c.showPage()
    c.save()

    manifest_json = write_manifest_for_primary(
        target_path=pdf_path,
        artifacts=[pdf_path],
        context={"invoice_id": invoice_id, "ssot_root": str(ssot_root)},
    )
    manifest_sha = manifest_json.with_suffix(".sha256")

    rel_artifact = to_rel(pdf_path, repo_root)
    update_row_by_pk(ssot_root=ssot_root, name="invoices", pk_value=invoice_id, updates={"artifact_path": rel_artifact})

    return InvoiceBuildResult(
        invoice_id=invoice_id,
        pdf_path=pdf_path,
        manifest_json=manifest_json,
        manifest_sha256=manifest_sha,
    )


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="python -m src.invoice_build", description="Build invoice PDF from SSOT invoices.csv"
    )
    p.add_argument("--invoice-id", required=True)
    p.add_argument("--ssot-root", default=None, help="SSOT root path (default: auto)")
    p.add_argument("--out", default="output", help="Output folder (default: output)")
    p.add_argument("--from-ssot", action="store_true", help="Read invoice row from SSOT (default behavior)")
    return p


def main() -> int:
    args = build_parser().parse_args()

    repo_root = project_root()
    ssot_root = resolve_ssot_root(repo_root, args.ssot_root)
    out_dir = (Path(args.out) if Path(args.out).is_absolute() else (repo_root / args.out)).resolve()

    res = build_invoice(invoice_id=str(args.invoice_id), ssot_root=ssot_root, out_dir=out_dir)

    print(f"[OK] invoice pdf: {res.pdf_path}")
    print(f"[OK] manifest: {res.manifest_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
