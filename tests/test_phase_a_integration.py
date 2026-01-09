from __future__ import annotations

import json
from pathlib import Path

# Local imports
from src.automation import run_automation
from src.case_pack import (
    _parse_attachments_from_response_manifest,
    build_case_pack,
)


def _write_csv(path: Path, header: list[str], rows: list[list[str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [",".join(header) + "\n"]
    for r in rows:
        lines.append(",".join([str(x) for x in r]) + "\n")
    path.write_text("".join(lines), encoding="utf-8")


def test_automation_processes_txt_files_success(tmp_path: Path) -> None:
    src_dir = tmp_path / "inputs"
    out_dir = tmp_path / "out"
    src_dir.mkdir(parents=True, exist_ok=True)

    (src_dir / "a.txt").write_text("hello world", encoding="utf-8")
    (src_dir / "b.txt").write_text("second file", encoding="utf-8")
    (src_dir / "c.bin").write_bytes(b"\x00\x01\x02")

    code = run_automation(
        project_root=Path(__file__).resolve().parents[1],
        input_path_str=str(src_dir),
        output_dir_str=str(out_dir),
        zip_enabled=False,
    )

    assert code == 0
    reports = sorted(out_dir.glob("report_*__*.txt"))
    # Only .txt files should be processed
    assert len(reports) == 2
    contents = [p.read_text(encoding="utf-8") for p in reports]
    assert all("OK\nCharacters:" in c for c in contents)


def test_automation_no_files_returns_zero(tmp_path: Path) -> None:
    src_dir = tmp_path / "empty"
    out_dir = tmp_path / "out"
    src_dir.mkdir(parents=True, exist_ok=True)

    code = run_automation(
        project_root=Path(__file__).resolve().parents[1],
        input_path_str=str(src_dir),
        output_dir_str=str(out_dir),
        zip_enabled=False,
    )

    assert code == 0
    assert not list(out_dir.glob("report_*__*.txt"))


def test_case_pack_build_minimal_success(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[1]

    # Minimal SSOT structure
    ssot_root = tmp_path / "SSOT"
    registers = ssot_root / "registers"
    registers.mkdir(parents=True, exist_ok=True)

    # Minimal artifact directory with a file and response.manifest.json
    case_id = "CASE123"
    art_dir = tmp_path / "artifacts" / case_id
    art_dir.mkdir(parents=True, exist_ok=True)
    (art_dir / "doc.txt").write_text("payload", encoding="utf-8")

    # response.manifest.json referencing an attachment
    attachment_dir = tmp_path / "attachments"
    attachment_dir.mkdir(parents=True, exist_ok=True)
    att_file = attachment_dir / "note.txt"
    att_file.write_text("attachment", encoding="utf-8")

    manifest = {
        "context": {
            "attachments": [
                str(att_file),
                {"path": str(att_file)},
            ]
        }
    }
    (art_dir / "response.manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # Registry row pointing to artifact_path (relative to repo root)
    header = [
        "id",
        "authority",
        "aktenzeichen",
        "deadline",
        "doc_type",
        "created_at",
        "artifact_path",
        "extra_paths",
        "status",
        "title",
    ]
    rows = [
        [
            case_id,
            "Test Authority",
            "A-0001",
            "",
            "letter",
            "",
            str(art_dir.relative_to(repo_root)),
            str(attachment_dir.relative_to(repo_root)),
            "open",
            "Test Case",
        ]
    ]
    _write_csv(registers / "legal_cases.csv", header, rows)

    out_dir = tmp_path / "out"
    res = build_case_pack(
        case_id=case_id,
        ssot_root=ssot_root,
        out_dir=out_dir,
        include_statepack=False,
        pdf=False,
    )

    # Basic assertions on outputs
    assert res.casepack_root.exists()
    assert res.manifest_json.exists()
    assert res.export_zip.exists()

    # Index and inventory should exist
    idx_dir = res.casepack_root / "00_INDEX"
    assert (idx_dir / "CASEPACK_INDEX.md").exists()
    assert (idx_dir / "FILE_INVENTORY.csv").exists()
    assert (idx_dir / "HASHES.sha256").exists()


def test_parse_attachments_from_response_manifest(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[1]

    att_a = tmp_path / "a.txt"
    att_b = tmp_path / "b.txt"
    att_a.write_text("A", encoding="utf-8")
    att_b.write_text("B", encoding="utf-8")

    payload = {
        "context": {
            "attachments": [
                str(att_a),
                {"path": str(att_b)},
                {"path_rel": str(att_a.relative_to(repo_root))},
                {"file": str(att_b.name)},
            ]
        }
    }

    mf = tmp_path / "response.manifest.json"
    mf.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    paths = _parse_attachments_from_response_manifest(mf)

    # Should include at least the absolute paths we added
    assert any(p.name == att_a.name for p in paths)
    assert any(p.name == att_b.name for p in paths)


def test_case_pack_letter_placeholder_written_when_missing(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[1]

    # Setup minimal SSOT with registry row pointing to artifact dir
    ssot_root = tmp_path / "SSOT"
    registers = ssot_root / "registers"
    registers.mkdir(parents=True, exist_ok=True)

    case_id = "CASE_PLACEHOLDER"
    art_dir = tmp_path / "artifacts" / case_id
    art_dir.mkdir(parents=True, exist_ok=True)
    # Ensure no 'anschreiben_email.txt' exists to trigger placeholder path
    (art_dir / "doc.txt").write_text("payload", encoding="utf-8")

    header = [
        "id",
        "authority",
        "aktenzeichen",
        "deadline",
        "doc_type",
        "created_at",
        "artifact_path",
        "extra_paths",
        "status",
        "title",
    ]
    rows = [
        [
            case_id,
            "Test Authority",
            "A-0002",
            "",
            "letter",
            "",
            str(art_dir.relative_to(repo_root)),
            "",
            "open",
            "Placeholder Letter Case",
        ]
    ]
    _write_csv(registers / "legal_cases.csv", header, rows)

    out_dir = tmp_path / "out"
    res = build_case_pack(
        case_id=case_id,
        ssot_root=ssot_root,
        out_dir=out_dir,
        include_statepack=False,
        pdf=False,
    )

    letter_path = res.casepack_root / "01_LETTER" / "anschreiben_email.txt"
    assert letter_path.exists(), "Expected placeholder letter to be written"
    content = letter_path.read_text(encoding="utf-8")
    # Placeholder should include clear marker lines
    assert "[DRAFT] Anschreiben Email (placeholder)" in content
    assert "Sehr geehrte Damen und Herren," in content
