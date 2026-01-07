"""
Legal document rendering for vo3lkr case packing.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class RenderResult:
    """Result of legal document rendering."""
    pdf: Path | None = None
    email_body_txt: Path | None = None


def render_letter_bundle(
    *,
    template_path: Path,
    data: dict[str, Any],
    out_dir: Path,
    pdf: bool = False,
    docx: bool = False,
) -> RenderResult:
    """
    Render a legal letter from template and data.
    
    Args:
        template_path: Path to letter template (markdown or other)
        data: Dictionary with letter fields (recipient_name, address, subject, body, etc.)
        out_dir: Output directory for rendered documents
        pdf: Whether to generate PDF
        docx: Whether to generate DOCX
        
    Returns:
        RenderResult with paths to generated files
    """
    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate simple text-based email body
    email_body_lines = [
        f"An: {data.get('recipient_name', '')}",
        f"Betreff: {data.get('subject', '')}",
        "",
        "---",
        "",
        data.get("body", ""),
        "",
        "Mit freundlichen Grüßen,",
        f"{data.get('signature_name', '')}",
    ]
    
    email_body_txt = out_dir / "email_body.txt"
    email_body_txt.write_text("\n".join(email_body_lines), encoding="utf-8")
    
    pdf_path: Path | None = None
    if pdf:
        # Generate minimal PDF (placeholder)
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.pdfgen import canvas
            
            pdf_path = out_dir / "letter.pdf"
            c = canvas.Canvas(str(pdf_path), pagesize=A4)
            c.setFont("Helvetica", 12)
            c.drawString(50, 750, data.get("recipient_name", ""))
            c.drawString(50, 700, data.get("subject", ""))
            c.showPage()
            c.save()
        except ImportError:
            # ReportLab not available - skip PDF generation
            pass
    
    return RenderResult(pdf=pdf_path, email_body_txt=email_body_txt)


__all__ = ["render_letter_bundle", "RenderResult"]
