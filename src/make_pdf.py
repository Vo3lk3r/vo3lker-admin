import logging
import sys
from pathlib import Path
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from src.evidence import write_manifest_for_path, write_manifest_for_primary

logger = logging.getLogger(__name__)


def main():
    root = Path(__file__).resolve().parents[1]     # project root
    out_dir = root / "out"
    out_dir.mkdir(parents=True, exist_ok=True)

    ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    pdf_path = out_dir / f"VO3LK3R_TEST_PDF__{ts}.pdf"

    c = canvas.Canvas(str(pdf_path), pagesize=A4)
    w, h = A4

    c.setTitle("Vo3lk3r Test PDF")
    c.setFont("Helvetica-Bold", 18)
    c.drawString(60, h - 80, "Vo3lk3r – Test PDF (Pipeline Check)")

    c.setFont("Helvetica", 12)
    c.drawString(60, h - 120, f"Generated: {datetime.now().isoformat(timespec='seconds')}")
    c.drawString(60, h - 140, f"Path: {pdf_path}")

    c.setFont("Helvetica", 11)
    lines = [
        "Zweck:",
        "- Proof: Python-Venv funktioniert",
        "- Proof: reportlab erzeugt PDF sauber",
        "- Nächster Schritt: Templates (Behörden / Produkte / Reports)",
    ]
    y = h - 180
    for line in lines:
        c.drawString(60, y, line)
        y -= 18

    c.showPage()
    c.save()

    src_path = Path(__file__).resolve()
    input_manifest_path, input_manifest_sha_path = write_manifest_for_path(
        target_path=src_path,
        artifacts=[src_path],
        context={
            "pipeline": "test_pdf_input",
            "out_dir": str(out_dir),
        },
        manifest_dir=out_dir,
        manifest_stem=src_path.stem,
    )

    manifest_path, manifest_sha_path = write_manifest_for_primary(
        primary_path=pdf_path,
        artifacts=[pdf_path],
        context={
            "pipeline": "test_pdf",
            "out_dir": str(out_dir),
        },
    )

    logger.info("[OK] PDF created: %s", pdf_path)
    logger.info("[OK] Input manifest: %s", input_manifest_path)
    logger.info("[OK] Manifest: %s", manifest_path)


if __name__ == "__main__":
    main()
