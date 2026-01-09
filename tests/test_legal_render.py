from __future__ import annotations

import sys
from pathlib import Path

from src.legal_render import RenderResult, render_letter_bundle


def _install_fake_reportlab(monkeypatch, target_pdf: Path) -> None:
    class FakeCanvas:
        def __init__(self, path, pagesize=None):
            self._path = Path(path)

        def setFont(self, *args, **kwargs):  # noqa: N802 - mirror reportlab API
            pass

        def drawString(self, *args, **kwargs):  # noqa: N802 - mirror reportlab API
            pass

        def showPage(self):  # noqa: N802 - mirror reportlab API
            pass

        def save(self):
            self._path.write_bytes(b"PDF")

    class FakePagesizes:
        A4 = (210, 297)

    fake_canvas_module = type(sys)("canvas")
    fake_canvas_module.Canvas = FakeCanvas

    fake_pdfgen_module = type(sys)("pdfgen")
    fake_pdfgen_module.canvas = fake_canvas_module

    fake_pagesizes_module = type(sys)("pagesizes")
    fake_pagesizes_module.A4 = FakePagesizes.A4

    fake_lib_module = type(sys)("lib")
    fake_lib_module.pagesizes = fake_pagesizes_module

    fake_reportlab = type(sys)("reportlab")
    fake_reportlab.lib = fake_lib_module
    fake_reportlab.pdfgen = fake_pdfgen_module

    monkeypatch.setitem(sys.modules, "reportlab", fake_reportlab)
    monkeypatch.setitem(sys.modules, "reportlab.lib", fake_lib_module)
    monkeypatch.setitem(sys.modules, "reportlab.lib.pagesizes", fake_pagesizes_module)
    monkeypatch.setitem(sys.modules, "reportlab.pdfgen", fake_pdfgen_module)
    monkeypatch.setitem(sys.modules, "reportlab.pdfgen.canvas", fake_canvas_module)


def test_render_letter_bundle_creates_files(tmp_path, monkeypatch):
    template_path = tmp_path / "template.md"
    template_path.write_text("{{subject}}", encoding="utf-8")

    _install_fake_reportlab(monkeypatch, tmp_path / "letter.pdf")

    data = {
        "recipient_name": "Example Recipient",
        "subject": "Subject Line",
        "body": "Body text",
        "signature_name": "Signer",
    }

    result: RenderResult = render_letter_bundle(
        template_path=template_path,
        data=data,
        out_dir=tmp_path,
        pdf=True,
        docx=False,
    )

    email_text = result.email_body_txt.read_text(encoding="utf-8")
    assert "Subject Line" in email_text
    assert "Example Recipient" in email_text
    assert result.pdf is not None
    assert result.pdf.exists()
    assert result.email_body_txt.exists()


def test_render_letter_bundle_handles_missing_reportlab(tmp_path, monkeypatch):
    template_path = tmp_path / "template.md"
    template_path.write_text("template", encoding="utf-8")

    # Force ImportError when attempting to import reportlab modules
    import builtins

    real_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name.startswith("reportlab"):
            raise ImportError("missing")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)

    data = {"recipient_name": "NoPDF", "subject": "Subj", "body": "Body", "signature_name": "Sig"}

    result = render_letter_bundle(
        template_path=template_path,
        data=data,
        out_dir=tmp_path,
        pdf=True,
        docx=False,
    )

    assert result.pdf is None
    assert result.email_body_txt.exists()
