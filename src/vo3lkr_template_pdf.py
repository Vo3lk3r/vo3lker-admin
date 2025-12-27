from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from datetime import datetime
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from src.evidence import write_manifest_for_path, write_manifest_for_primary

logger = logging.getLogger(__name__)


def load_config(template_name: str, templates_dir: Path) -> dict:
    cfg_path = templates_dir / f"{template_name}.json"
    if not cfg_path.exists():
        raise FileNotFoundError(f"Template config not found: {cfg_path}")
    with cfg_path.open("r", encoding="utf-8") as f:
        return json.load(f)


def out_path(out_dir: Path, prefix: str) -> Path:
    ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    return out_dir / f"{prefix}__{ts}.pdf"


def draw_lines(c: canvas.Canvas, x: float, y: float, lines: list[str], leading: float = 5.5*mm) -> float:
    """Draw lines top-down; returns final y."""
    for line in lines:
        c.drawString(x, y, line)
        y -= leading
    return y


def render_behoerde(c: canvas.Canvas, cfg: dict) -> None:
    w, h = A4
    left = 20*mm
    top = h - 20*mm

    frm = cfg.get("from", {})
    to = cfg.get("to", {})

    # Header (sender)
    y = top
    sender_lines = [
        frm.get("name", ""),
        frm.get("street", ""),
        frm.get("zip_city", ""),
        frm.get("phone", ""),
        frm.get("email", ""),
    ]
    sender_lines = [s for s in sender_lines if s]
    y = draw_lines(c, left, y, sender_lines, leading=5*mm)

    # Recipient block
    y -= 8*mm
    recip_lines = [
        to.get("org", ""),
        to.get("dept", ""),
        to.get("street", ""),
        to.get("zip_city", ""),
    ]
    recip_lines = [s for s in recip_lines if s]
    y = draw_lines(c, left, y, recip_lines, leading=5*mm)

    # Date (right side)
    date_str = datetime.now().strftime("%d.%m.%Y")
    c.drawRightString(w - 20*mm, top, date_str)

    # Subject + reference
    y -= 10*mm
    c.setFont("Helvetica-Bold", 12)
    c.drawString(left, y, cfg.get("subject", "Betreff"))
    c.setFont("Helvetica", 10)
    y -= 7*mm
    ref = cfg.get("reference", "")
    if ref:
        c.drawString(left, y, ref)
        y -= 8*mm
    else:
        y -= 2*mm

    # Body
    body = cfg.get("body", [])
    if not isinstance(body, list):
        body = [str(body)]
    c.setFont("Helvetica", 11)
    y = draw_lines(c, left, y, [str(x) for x in body], leading=6*mm)

    # Footer (optional)
    footer = cfg.get("footer", "")
    if footer:
        y -= 6*mm
        c.setFont("Helvetica-Oblique", 10)
        c.drawString(left, y, footer)


def render_produkt(c: canvas.Canvas, cfg: dict) -> None:
    w, h = A4
    left = 20*mm
    y = h - 25*mm

    product = cfg.get("product", {})
    c.setFont("Helvetica-Bold", 18)
    c.drawString(left, y, product.get("name", "Produkt"))
    y -= 9*mm

    c.setFont("Helvetica", 12)
    subtitle = product.get("subtitle", "")
    if subtitle:
        c.drawString(left, y, subtitle)
        y -= 10*mm

    c.setFont("Helvetica", 11)
    meta_line = f"Preis: {product.get('price','')}  |  {product.get('audience','')}"
    c.drawString(left, y, meta_line)
    y -= 12*mm

    c.setFont("Helvetica-Bold", 13)
    c.drawString(left, y, "Highlights")
    y -= 7*mm

    c.setFont("Helvetica", 11)
    highlights = cfg.get("highlights", [])
    for hlt in highlights:
        c.drawString(left, y, f"• {hlt}")
        y -= 6*mm

    y -= 6*mm
    c.setFont("Helvetica-Bold", 13)
    c.drawString(left, y, "Inhalt")
    y -= 7*mm

    c.setFont("Helvetica", 11)
    contents = cfg.get("contents", [])
    for item in contents:
        c.drawString(left, y, f"• {item}")
        y -= 6*mm

    y -= 10*mm
    c.setFont("Helvetica-Bold", 12)
    c.drawString(left, y, cfg.get("cta", "CTA"))
    y -= 6*mm

    c.setFont("Helvetica-Oblique", 10)
    c.drawString(left, y, f"Generated: {datetime.now().isoformat(timespec='seconds')}")


def render_report(c: canvas.Canvas, cfg: dict) -> None:
    w, h = A4
    left = 20*mm
    y = h - 25*mm

    report = cfg.get("report", {})
    c.setFont("Helvetica-Bold", 16)
    c.drawString(left, y, report.get("name", "Report"))
    y -= 8*mm

    c.setFont("Helvetica", 11)
    c.drawString(left, y, report.get("period", ""))
    y -= 6*mm
    c.drawString(left, y, report.get("owner", ""))
    y -= 12*mm

    c.setFont("Helvetica-Bold", 13)
    c.drawString(left, y, "KPIs")
    y -= 7*mm

    c.setFont("Helvetica", 11)
    for kpi in cfg.get("kpis", []):
        c.drawString(left, y, f"• {kpi.get('name','')}: {kpi.get('value','')}")
        y -= 6*mm

    y -= 10*mm
    c.setFont("Helvetica-Bold", 13)
    c.drawString(left, y, "Notizen")
    y -= 7*mm

    c.setFont("Helvetica", 11)
    for note in cfg.get("notes", []):
        c.drawString(left, y, f"• {note}")
        y -= 6*mm

    y -= 10*mm
    c.setFont("Helvetica-Oblique", 10)
    c.drawString(left, y, f"Generated: {datetime.now().isoformat(timespec='seconds')}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Vo3lk3r PDF Template Generator (ReportLab)")
    parser.add_argument("--template", choices=["behoerde", "produkt", "report"], required=True)
    parser.add_argument("--templates-dir", default="templates", help="Folder with JSON templates")
    # Backwards-compatible: accept both --out and --out-dir (dest -> out_dir)
    parser.add_argument("--out", "--out-dir", dest="out_dir", default="out", help="Output folder (alias: --out-dir)")
    parser.add_argument("--prefix", default=None, help="Override filename prefix")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    templates_dir = (root / args.templates_dir).resolve()
    out_dir = (root / args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    cfg_path = templates_dir / f"{args.template}.json"
    cfg = load_config(args.template, templates_dir)
    prefix = args.prefix or f"VO3LK3R_{args.template.upper()}"
    pdf_path = out_path(out_dir, prefix)

    c = canvas.Canvas(str(pdf_path), pagesize=A4)

    if args.template == "behoerde":
        render_behoerde(c, cfg)
    elif args.template == "produkt":
        render_produkt(c, cfg)
    else:
        render_report(c, cfg)

    c.showPage()
    c.save()

    input_manifest_path, input_manifest_sha_path = write_manifest_for_path(
        target_path=cfg_path,
        artifacts=[cfg_path],
        context={
            "pipeline": "template_pdf_input",
            "template": args.template,
            "templates_dir": str(templates_dir),
            "out_dir": str(out_dir),
        },
        manifest_dir=out_dir,
        manifest_stem=cfg_path.stem,
    )

    manifest_path, manifest_sha_path = write_manifest_for_primary(
        primary_path=pdf_path,
        artifacts=[pdf_path],
        context={
            "pipeline": "template_pdf",
            "template": args.template,
            "templates_dir": str(templates_dir),
            "out_dir": str(out_dir),
        },
    )

    logger.info("Generated: %s", pdf_path)
    logger.info("Input manifest: %s", input_manifest_path)
    logger.info("Manifest: %s", manifest_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
