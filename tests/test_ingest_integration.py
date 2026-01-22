import csv
import json
import os
from pathlib import Path

from src.ingest import run_ingest_once


def setup_ssot(root: Path):
    """Creates a minimal SSOT structure in root."""
    system = root / "01_SYSTEM"
    registers = system / "registers"
    schemas = system / "schemas"
    registers.mkdir(parents=True)
    schemas.mkdir(parents=True)

    # legal_cases.csv
    legal_csv = registers / "legal_cases.csv"
    header = ",".join(
        [
            "id",
            "created_at",
            "status",
            "title",
            "priority",
            "authority",
            "doc_type",
            "artifact_path",
            "source",
            "deadline",
            "aktenzeichen",
            "extra_paths",
        ]
    )
    print(f"DEBUG: Writing header to {legal_csv}: {header}")
    legal_csv.write_text(f"{header}\n", encoding="utf-8")

    # legal_cases.schema.json (minimal)
    legal_schema = schemas / "legal_cases.schema.json"
    required_fields = [
        "id",
        "created_at",
        "status",
        "title",
        "priority",
        "authority",
        "doc_type",
        "artifact_path",
        "source",
        "deadline",
        "aktenzeichen",
        "extra_paths",
    ]
    schema_content = {
        "type": "object",
        "properties": {k: {"type": "string"} for k in required_fields},
        "required": required_fields,
    }
    legal_schema.write_text(json.dumps(schema_content), encoding="utf-8")


def setup_inbox(root: Path):
    """Creates inbox with a test message."""
    inbox = root / "data" / "inbox" / "email"
    inbox.mkdir(parents=True)

    msg_content = """FROM: test@example.com
SUBJECT: Test Case 123
TAGS: LEGAL, HIGH_PRIORITY

This is a test case description.
"""
    (inbox / "test_msg.txt").write_text(msg_content, encoding="utf-8")
    return inbox / "test_msg.txt"


def test_ingest_email_to_legal_ssot(tmp_path, monkeypatch):
    """
    Integration test for ingesting an email message tagged as LEGAL.
    Verifies SSOT update and artifact generation.
    """
    # 1. Setup Environment
    project_root = tmp_path
    setup_ssot(project_root)
    setup_inbox(project_root)

    # Mock project root resolution in ingest via cli arg or env var is hard?
    # Actually ingest.py uses Path.cwd() or arg.
    # But wait, main() parses args.

    # We'll run main with arguments pointing to our temp paths.
    # But ingest.py main assumes project_root is derived or current.
    # Let's check ingest.py main again.

    # It seems ingest.py doesn't have a --project-root arg explicitly?
    # It uses src.paths or assumes CWD.
    # Let's monkeypatch Path.cwd() or similar if needed.
    # Actually, let's just pass --ssot-root pointing to our tmp ssot.

    # However, ingest logic for "inbox" relies on connector.inbox_dir(project_root).
    # If we can't control project_root easily, connector might look in real project root.
    # src.connectors.email_mock.EmailMockConnector uses project_root passed to it.
    # src.ingest.process_all_connectors calls get_connector_registry(), then iterates.
    # It calculates project_root = Path.cwd() usually?

    # Let's check ingest.py:
    # def main():
    #     parser.add_argument("--project-root", ...) ?

    # If not, we might need to change CWD.

    cwd_save = os.getcwd()
    os.chdir(project_root)
    try:
        # 2. Run Ingest
        # We call run_ingest_once directly to control project_root
        results = run_ingest_once(
            project_root=project_root, connectors=["email"], zip_enabled=False, ssot_root=project_root / "01_SYSTEM"
        )

        # Check results
        assert len(results) == 1
        assert results[0].status == "processed"

        # 3. Verify SSOT Update
        legal_csv = project_root / "01_SYSTEM" / "registers" / "legal_cases.csv"
        rows = list(csv.DictReader(legal_csv.open(encoding="utf-8")))
        assert len(rows) == 1
        row = rows[0]
        assert row["title"] == "Test Case 123"
        assert row["source"] == "email"
        assert row["status"] == "open"

        # 4. Verify Artifacts
        outbox = project_root / "data" / "outbox" / "email"
        assert outbox.exists()
        # Should contain a folder for the message or file?
        # Ingest logic: _ensure_primary_artifact -> creates file in outbox_dir/YYYY/MM/DD/guid.txt
        # Let's just check if ANY file exists in outbox recursively
        files = list(outbox.rglob("*"))
        files = [f for f in files if f.is_file()]
        assert len(files) >= 1  # .pdf (manifest is in registers)

        pdf_files = [f for f in files if f.suffix == ".pdf"]
        assert len(pdf_files) > 0
        # Check if content is present (fallback PDF contains text)
        assert b"This is a test case description" in pdf_files[0].read_bytes()

        # Check manifest in registers dir (primary evidence is the register update)
        registers_dir = project_root / "01_SYSTEM" / "registers"
        manifest_files = list(registers_dir.glob("*.manifest.json"))
        assert len(manifest_files) > 0
        manifest = json.loads(manifest_files[0].read_text(encoding="utf-8"))
        assert manifest["schema_version"] == "1.0"
        assert manifest["target"]["path"].endswith("legal_cases.csv")

        # 5. Verify Inbox Processed
        processed_dir = project_root / "data" / "inbox" / "email" / "_processed"
        assert processed_dir.exists()
        assert (processed_dir / "test_msg.txt").exists()

    finally:
        os.chdir(cwd_save)
