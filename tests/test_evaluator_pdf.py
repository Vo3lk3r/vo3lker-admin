from pathlib import Path

from eval.evaluators.data_integrity import DataIntegrityEvaluator


def test_data_integrity_pdf_validation(tmp_path: Path):
    """Test DataIntegrityEvaluator PDF validation."""
    output_dir = tmp_path / "output"
    output_dir.mkdir()

    # Create a valid PDF
    valid_pdf = output_dir / "report.pdf"
    valid_pdf.write_bytes(b"%PDF-1.4\n...content...")

    # Create an invalid PDF
    invalid_pdf = output_dir / "broken.pdf"
    invalid_pdf.write_bytes(b"This is not a PDF")

    evaluator = DataIntegrityEvaluator()
    result = evaluator(
        query_id="pdf_test",
        output_dir=output_dir,
        case_dir=tmp_path,  # Just to trigger validation
        artifact_paths=["report.pdf", "broken.pdf"],
    )

    # Check results
    assert "pdf_compliance" in result
    assert result["pdf_compliance"]["valid"] == 1
    assert result["pdf_compliance"]["invalid"] == 1
    assert any("broken.pdf" in f for f in result["pdf_compliance"]["invalid_files"])

    # Should fail due to broken PDF
    # (Assuming we implement strict check where invalid PDF causes failure)
    # But currently verify logic might be complex.
    # At least "pdf_compliance" should be False if invalid > 0
    assert result["pdf_compliance"]["status"] is False
