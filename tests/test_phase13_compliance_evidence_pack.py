from __future__ import annotations

import json
from pathlib import Path

from tools import phase13_compliance_evidence_pack as pack


def _seed_repo(root: Path, *, with_all_required: bool) -> None:
    required = pack.DEFAULT_REQUIRED
    for idx, rel in enumerate(required):
        if not with_all_required and idx == 0:
            continue
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f"seed:{rel}\n", encoding="utf-8")

    for rel in pack.DEFAULT_OPTIONAL[:2]:
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f"optional:{rel}\n", encoding="utf-8")


def test_phase13_compliance_evidence_pack_pass(tmp_path: Path) -> None:
    _seed_repo(tmp_path, with_all_required=True)
    out_zip = tmp_path / "reports/phase13/pack.zip"
    out_json = tmp_path / "reports/phase13/pack.json"
    out_md = tmp_path / "reports/phase13/pack.md"
    rc = pack.main(
        [
            "--repo-root",
            str(tmp_path),
            "--out-zip",
            str(out_zip),
            "--out-json",
            str(out_json),
            "--out-md",
            str(out_md),
            "--strict",
        ]
    )
    assert rc == 0
    report = json.loads(out_json.read_text(encoding="utf-8"))
    assert report["status"] == "PASS"
    assert report["missing_required"] == []
    assert out_zip.exists()


def test_phase13_compliance_evidence_pack_strict_fails_on_missing_required(tmp_path: Path) -> None:
    _seed_repo(tmp_path, with_all_required=False)
    out_zip = tmp_path / "reports/phase13/pack.zip"
    out_json = tmp_path / "reports/phase13/pack.json"
    out_md = tmp_path / "reports/phase13/pack.md"
    rc = pack.main(
        [
            "--repo-root",
            str(tmp_path),
            "--out-zip",
            str(out_zip),
            "--out-json",
            str(out_json),
            "--out-md",
            str(out_md),
            "--strict",
        ]
    )
    assert rc == 10
    report = json.loads(out_json.read_text(encoding="utf-8"))
    assert report["status"] == "FAIL"
    assert len(report["missing_required"]) == 1




