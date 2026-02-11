from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from src import invoice_build


def _write_invoices_csv(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "invoice_id",
        "created_at",
        "invoice_date",
        "due_date",
        "seller_name",
        "seller_address",
        "buyer_name",
        "buyer_address",
        "line_items_json",
        "subtotal_eur",
        "vat_rate",
        "vat_amount_eur",
        "total_eur",
        "currency",
        "status",
        "artifact_path",
    ]
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def _write_schema(path: Path, required: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"required": required}), encoding="utf-8")


def test_validate_line_items_rejects_bool_qty() -> None:
    raw = json.dumps([{"desc": "Service", "qty": True, "unit_price_eur": 10}])
    with pytest.raises(ValueError, match=r"\.qty must be a number"):
        invoice_build._validate_line_items_json(raw)


def test_validate_line_items_rejects_bool_unit_price() -> None:
    raw = json.dumps([{"desc": "Service", "qty": 1, "unit_price_eur": False}])
    with pytest.raises(ValueError, match=r"unit_price_eur must be a number"):
        invoice_build._validate_line_items_json(raw)


def test_build_invoice_happy_path(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    ssot_root = tmp_path / "ssot"
    out_dir = tmp_path / "out"
    repo_root = tmp_path

    required = [
        "invoice_id",
        "invoice_date",
        "due_date",
        "seller_name",
        "seller_address",
        "buyer_name",
        "buyer_address",
        "line_items_json",
        "subtotal_eur",
        "vat_rate",
        "vat_amount_eur",
        "total_eur",
        "currency",
        "artifact_path",
    ]
    _write_schema(ssot_root / "schemas" / "invoices.schema.json", required)

    line_items = [
        {"desc": "Audit", "qty": 1, "unit_price_eur": 100},
        {"desc": "Ops", "qty": 2, "unit_price_eur": 25},
    ]
    _write_invoices_csv(
        ssot_root / "registers" / "invoices.csv",
        [
            {
                "invoice_id": "INV-001",
                "created_at": "2026-02-11T00:00:00Z",
                "invoice_date": "2026-02-11",
                "due_date": "2026-02-25",
                "seller_name": "VO3LK3R",
                "seller_address": "Main Street 1",
                "buyer_name": "Client",
                "buyer_address": "Buyer Road 2",
                "line_items_json": json.dumps(line_items),
                "subtotal_eur": "150.00",
                "vat_rate": "0.19",
                "vat_amount_eur": "28.50",
                "total_eur": "178.50",
                "currency": "EUR",
                "status": "open",
                "artifact_path": "",
            }
        ],
    )

    updates_seen: dict[str, str] = {}

    def _fake_manifest(**_: object) -> Path:
        return tmp_path / "invoice.manifest.json"

    def _fake_update_row_by_pk(*, updates: dict[str, str], **__: object) -> tuple[Path, bool]:
        updates_seen.update(updates)
        return ssot_root / "registers" / "invoices.csv", True

    monkeypatch.setattr(invoice_build, "project_root", lambda: repo_root)
    monkeypatch.setattr(invoice_build, "write_manifest_for_primary", _fake_manifest)
    monkeypatch.setattr(invoice_build, "update_row_by_pk", _fake_update_row_by_pk)

    result = invoice_build.build_invoice(invoice_id="INV-001", ssot_root=ssot_root, out_dir=out_dir)

    assert result.invoice_id == "INV-001"
    assert result.pdf_path.exists()
    assert result.pdf_path.name == "invoice.pdf"
    assert result.manifest_json == tmp_path / "invoice.manifest.json"
    assert result.manifest_sha256 == tmp_path / "invoice.manifest.sha256"
    assert updates_seen["artifact_path"] == "out/invoices/INV-001/invoice.pdf"


def test_build_invoice_raises_for_subtotal_mismatch(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    ssot_root = tmp_path / "ssot"
    out_dir = tmp_path / "out"
    repo_root = tmp_path

    _write_schema(
        ssot_root / "schemas" / "invoices.schema.json",
        [
            "invoice_id",
            "line_items_json",
            "subtotal_eur",
            "vat_rate",
            "vat_amount_eur",
            "total_eur",
        ],
    )
    _write_invoices_csv(
        ssot_root / "registers" / "invoices.csv",
        [
            {
                "invoice_id": "INV-002",
                "created_at": "2026-02-11T00:00:00Z",
                "invoice_date": "2026-02-11",
                "due_date": "2026-02-25",
                "seller_name": "VO3LK3R",
                "seller_address": "Main Street 1",
                "buyer_name": "Client",
                "buyer_address": "Buyer Road 2",
                "line_items_json": json.dumps([{"desc": "Item", "qty": 1, "unit_price_eur": 100}]),
                "subtotal_eur": "90.00",
                "vat_rate": "0.19",
                "vat_amount_eur": "17.10",
                "total_eur": "107.10",
                "currency": "EUR",
                "status": "open",
                "artifact_path": "",
            }
        ],
    )

    monkeypatch.setattr(invoice_build, "project_root", lambda: repo_root)
    monkeypatch.setattr(invoice_build, "write_manifest_for_primary", lambda **_: tmp_path / "unused.json")
    monkeypatch.setattr(invoice_build, "update_row_by_pk", lambda **_: (ssot_root / "registers" / "invoices.csv", True))

    with pytest.raises(ValueError, match="subtotal_eur mismatch"):
        invoice_build.build_invoice(invoice_id="INV-002", ssot_root=ssot_root, out_dir=out_dir)
