from __future__ import annotations

import argparse
import hashlib
import json
import logging
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .evidence import write_manifest_for_primary


def _get_logger() -> logging.Logger:
    logger = logging.getLogger(__name__)
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    logger.propagate = False
    formatter = logging.Formatter("%(message)s")
    handler_out = logging.StreamHandler(sys.stdout)
    handler_out.setLevel(logging.INFO)
    handler_out.addFilter(lambda record: record.levelno < logging.ERROR)
    handler_out.setFormatter(formatter)
    handler_err = logging.StreamHandler(sys.stderr)
    handler_err.setLevel(logging.ERROR)
    handler_err.setFormatter(formatter)
    logger.addHandler(handler_out)
    logger.addHandler(handler_err)
    return logger


logger = _get_logger()


def _project_root() -> Path:
    # Contract: project root = Path(__file__).resolve().parents[1]
    return Path(__file__).resolve().parents[1]


def _load_json_arg(value: str) -> dict[str, Any]:
    p = Path(value)
    if p.exists() and p.is_file():
        payload = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError(f"JSON file must contain an object: {p}")
        return payload

    payload = json.loads(value)
    if not isinstance(payload, dict):
        raise ValueError("--data JSON must be an object")
    return payload


def _resolve_template_path(template_arg: str) -> Path:
    root = _project_root()
    candidate = (root / "01_SYSTEM" / "templates" / "legal" / template_arg).resolve()
    if candidate.exists():
        return candidate

    p = Path(template_arg)
    if p.is_absolute():
        return p.resolve()
    return (root / p).resolve()


def _normalize_newlines(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


_TOKEN_RE = re.compile(r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}")


def render_placeholders(template_text: str, data: dict[str, Any]) -> str:
    def repl(m: re.Match[str]) -> str:
        key = m.group(1)
        v = data.get(key, "")
        if v is None:
            return ""
        if isinstance(v, (list, dict)):
            return json.dumps(v, ensure_ascii=False)
        return str(v)

    return _TOKEN_RE.sub(repl, template_text)


def _render_attachments_list(data: dict[str, Any]) -> str:
    v = data.get("attachments_list")
    if isinstance(v, str):
        return v.strip()

    items = data.get("attachments")
    if not isinstance(items, list):
        return ""

    names: list[str] = []
    for it in items:
        if isinstance(it, str):
            s = it.strip()
            if s:
                names.append(s)
        elif isinstance(it, dict):
            s = str(it.get("name") or it.get("file") or it.get("path_rel") or it.get("path") or "").strip()
            if s:
                names.append(s)

    if not names:
        return ""

    lines = ["Anlagen:"]
    for n in names:
        lines.append(f"- {n}")
    return "\n".join(lines)


def _letter_id(template_name: str, data: dict[str, Any]) -> str:
    canonical = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    seed = f"{template_name}\n{canonical}".encode("utf-8")
    return hashlib.sha256(seed).hexdigest()[:12]


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_normalize_newlines(text).rstrip() + "\n", encoding="utf-8")


def _safe_lines(*parts: str) -> list[str]:
    out: list[str] = []
    for p in parts:
        s = str(p or "").strip("\n")
        out.append(s)
    return out


def build_letter_text(data: dict[str, Any]) -> str:
    sender_block = "\n".join([x for x in _safe_lines(
        str(data.get("sender_name") or ""),
        str(data.get("sender_address") or ""),
        str(data.get("sender_email") or ""),
        str(data.get("sender_phone") or ""),
    ) if x.strip()])

    recipient_block = "\n".join([x for x in _safe_lines(
        str(data.get("recipient_name") or ""),
        str(data.get("recipient_address") or ""),
    ) if x.strip()])

    place = str(data.get("place") or "").strip()
    date_s = str(data.get("date") or "").strip()
    subject = str(data.get("subject") or "").strip()
    reference_line = str(data.get("reference_line") or "").strip()
    body = str(data.get("body") or "").strip()
    attachments_list = _render_attachments_list(data)
    signature_name = str(data.get("signature_name") or "").strip()

    lines: list[str] = []
    if sender_block:
        lines.append(sender_block)
        lines.append("")
    if recipient_block:
        lines.append(recipient_block)
        lines.append("")
    if place or date_s:
        lines.append(", ".join([x for x in [place, date_s] if x]))
        lines.append("")
    if subject:
        lines.append(subject)
        lines.append("")
    if reference_line:
        lines.append(reference_line)
        lines.append("")
    if body:
        lines.append(body)
        lines.append("")
    if attachments_list:
        lines.append(attachments_list)
        lines.append("")
    lines.append("Mit freundlichen Grüßen")
    lines.append("")
    if signature_name:
        lines.append(signature_name)

    return "\n".join(lines).strip() + "\n"


def _wrap_text(text: str, max_chars: int) -> list[str]:
    words = text.split()
    if not words:
        return [""]
    lines: list[str] = []
    cur: list[str] = []
    for w in words:
        candidate = " ".join(cur + [w])
        if len(candidate) <= max_chars or not cur:
            cur.append(w)
        else:
            lines.append(" ".join(cur))
            cur = [w]
    if cur:
        lines.append(" ".join(cur))
    return lines


def render_pdf(*, out_path: Path, data: dict[str, Any]) -> None:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas

    out_path.parent.mkdir(parents=True, exist_ok=True)

    c = canvas.Canvas(str(out_path), pagesize=A4)
    width, height = A4

    left = 20 * mm
    right = width - 20 * mm
    y = height - 20 * mm

    sender_lines = [
        str(data.get("sender_name") or "").strip(),
        str(data.get("sender_address") or "").strip(),
        str(data.get("sender_email") or "").strip(),
        str(data.get("sender_phone") or "").strip(),
    ]
    sender_lines = [x for x in sender_lines if x]

    recipient_lines = [
        str(data.get("recipient_name") or "").strip(),
        str(data.get("recipient_address") or "").strip(),
    ]
    recipient_lines = [x for x in recipient_lines if x]

    place = str(data.get("place") or "").strip()
    date_s = str(data.get("date") or "").strip()
    subject = str(data.get("subject") or "").strip()
    reference_line = str(data.get("reference_line") or "").strip()
    body = str(data.get("body") or "").strip()
    signature_name = str(data.get("signature_name") or "").strip()

    c.setFont("Helvetica", 10)

    # Sender block (top-left)
    for line in sender_lines:
        c.drawString(left, y, line)
        y -= 4.5 * mm

    y -= 6 * mm

    # Recipient block
    for line in recipient_lines:
        c.drawString(left, y, line)
        y -= 5 * mm

    y -= 8 * mm

    # Date line (right aligned)
    if place or date_s:
        date_line = ", ".join([x for x in [place, date_s] if x])
        c.drawRightString(right, y, date_line)
        y -= 10 * mm

    # Subject (bold)
    if subject:
        c.setFont("Helvetica-Bold", 12)
        c.drawString(left, y, subject)
        y -= 8 * mm
        c.setFont("Helvetica", 10)

    # Reference line
    if reference_line:
        c.drawString(left, y, reference_line)
        y -= 8 * mm

    # Body paragraphs
    max_chars = 95
    for para in [p.strip() for p in _normalize_newlines(body).split("\n\n") if p.strip()]:
        for line in _wrap_text(para, max_chars=max_chars):
            c.drawString(left, y, line)
            y -= 4.5 * mm
            if y < 20 * mm:
                c.showPage()
                c.setFont("Helvetica", 10)
                y = height - 20 * mm
        y -= 4.5 * mm

    # Signature
    c.drawString(left, y, "Mit freundlichen Grüßen")
    y -= 15 * mm
    if signature_name:
        c.drawString(left, y, signature_name)

    c.showPage()
    c.save()


def render_docx(*, out_path: Path, data: dict[str, Any]) -> None:
    try:
        from docx import Document
    except ImportError as e:
        raise RuntimeError(
            "python-docx is required for --docx. Install via requirements.txt or pip install python-docx"
        ) from e

    out_path.parent.mkdir(parents=True, exist_ok=True)

    doc = Document()

    def add_block(lines: list[str]) -> None:
        for line in lines:
            if line.strip():
                doc.add_paragraph(line)
        doc.add_paragraph("")

    sender_lines = [
        str(data.get("sender_name") or "").strip(),
        str(data.get("sender_address") or "").strip(),
        str(data.get("sender_email") or "").strip(),
        str(data.get("sender_phone") or "").strip(),
    ]
    sender_lines = [x for x in sender_lines if x]

    recipient_lines = [
        str(data.get("recipient_name") or "").strip(),
        str(data.get("recipient_address") or "").strip(),
    ]
    recipient_lines = [x for x in recipient_lines if x]

    add_block(sender_lines)
    add_block(recipient_lines)

    place = str(data.get("place") or "").strip()
    date_s = str(data.get("date") or "").strip()
    if place or date_s:
        doc.add_paragraph(", ".join([x for x in [place, date_s] if x]))
        doc.add_paragraph("")

    subject = str(data.get("subject") or "").strip()
    if subject:
        p = doc.add_paragraph()
        r = p.add_run(subject)
        r.bold = True

    reference_line = str(data.get("reference_line") or "").strip()
    if reference_line:
        doc.add_paragraph(reference_line)

    body = str(data.get("body") or "").strip()
    for para in [p.strip() for p in _normalize_newlines(body).split("\n\n") if p.strip()]:
        doc.add_paragraph(para)

    attachments_list = _render_attachments_list(data)
    if attachments_list:
        doc.add_paragraph("")
        for line in attachments_list.splitlines():
            doc.add_paragraph(line)

    doc.add_paragraph("")
    doc.add_paragraph("Mit freundlichen Grüßen")
    doc.add_paragraph("")

    signature_name = str(data.get("signature_name") or "").strip()
    if signature_name:
        doc.add_paragraph(signature_name)

    doc.save(str(out_path))


@dataclass(frozen=True)
class LegalRenderResult:
    out_dir: Path
    letter_txt: Path
    email_body_txt: Path
    pdf: Path | None
    docx: Path | None
    manifests: list[tuple[Path, Path]]


def render_letter_bundle(
    *,
    template_path: Path,
    data: dict[str, Any],
    out_dir: Path,
    pdf: bool,
    docx: bool,
) -> LegalRenderResult:
    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    template_text = template_path.read_text(encoding="utf-8")

    data2 = dict(data)
    data2["attachments_list"] = _render_attachments_list(data2)

    rendered_md = render_placeholders(template_text, data2)
    template_name = template_path.name
    lid = _letter_id(template_name, data2)

    letter_txt = (out_dir / f"LETTER_{lid}.txt").resolve()
    email_body_txt = (out_dir / f"EMAIL_BODY_{lid}.txt").resolve()

    # Normalized letter text for audit (not markdown-dependent; stable layout).
    _write_text(letter_txt, build_letter_text(data2))

    # Email body is just the body field.
    _write_text(email_body_txt, str(data2.get("body") or "").strip() + "\n")

    artifacts: list[Path] = [letter_txt, email_body_txt]
    manifests: list[tuple[Path, Path]] = []

    manifests.append(
        write_manifest_for_primary(
            primary_path=letter_txt,
            artifacts=[letter_txt],
            context={"template": template_name, "letter_id": lid, "kind": "letter_txt"},
            schema_version="1.0",
        )
    )
    manifests.append(
        write_manifest_for_primary(
            primary_path=email_body_txt,
            artifacts=[email_body_txt],
            context={"template": template_name, "letter_id": lid, "kind": "email_body_txt"},
            schema_version="1.0",
        )
    )

    pdf_path: Path | None = None
    if pdf:
        pdf_path = (out_dir / f"LETTER_{lid}.pdf").resolve()
        render_pdf(out_path=pdf_path, data=data2)
        artifacts.append(pdf_path)
        manifests.append(
            write_manifest_for_primary(
                primary_path=pdf_path,
                artifacts=[pdf_path],
                context={"template": template_name, "letter_id": lid, "kind": "pdf"},
                schema_version="1.0",
            )
        )

    docx_path: Path | None = None
    if docx:
        docx_path = (out_dir / f"LETTER_{lid}.docx").resolve()
        render_docx(out_path=docx_path, data=data2)
        artifacts.append(docx_path)
        manifests.append(
            write_manifest_for_primary(
                primary_path=docx_path,
                artifacts=[docx_path],
                context={"template": template_name, "letter_id": lid, "kind": "docx"},
                schema_version="1.0",
            )
        )

    _ = rendered_md  # kept for future; not written to disk by default

    return LegalRenderResult(
        out_dir=out_dir,
        letter_txt=letter_txt,
        email_body_txt=email_body_txt,
        pdf=pdf_path,
        docx=docx_path,
        manifests=manifests,
    )


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m src.legal_render", description="DIN 5008-ish letter rendering")
    p.add_argument("--template", required=True, help="Template file name under 01_SYSTEM/templates/legal/")
    p.add_argument("--data", required=True, help="JSON string or path to JSON file")
    p.add_argument("--out", required=True, help="Output directory")
    p.add_argument("--pdf", action="store_true", help="Also render a PDF")
    p.add_argument("--docx", action="store_true", help="Also render a DOCX (requires python-docx)")
    return p


def main() -> int:
    args = build_parser().parse_args()

    repo_root = _project_root()
    template_path = _resolve_template_path(str(args.template))
    data = _load_json_arg(str(args.data))

    out_dir = Path(str(args.out))
    out_dir = (out_dir if out_dir.is_absolute() else (repo_root / out_dir)).resolve()

    res = render_letter_bundle(
        template_path=template_path,
        data=data,
        out_dir=out_dir,
        pdf=bool(args.pdf),
        docx=bool(args.docx),
    )

    logger.info("[OK] out: %s", res.out_dir)
    logger.info("[OK] letter_txt: %s", res.letter_txt)
    logger.info("[OK] email_body_txt: %s", res.email_body_txt)
    if res.pdf:
        logger.info("[OK] pdf: %s", res.pdf)
    if res.docx:
        logger.info("[OK] docx: %s", res.docx)
    for mj, ms in res.manifests:
        logger.info("[OK] manifest: %s", mj)
        logger.info("[OK] manifest_sha: %s", ms)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
