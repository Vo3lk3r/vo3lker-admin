from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

from tools import phase15_compliance_evidence_pack as pack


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


def _new_test_root() -> Path:
    root = Path(".pytest_tmp_p1508_cases") / f"case_{uuid.uuid4().hex}"
    root.mkdir(parents=True, exist_ok=True)
    return root


def test_phase15_compliance_evidence_pack_pass() -> None:
    root = _new_test_root()
    try:
        _seed_repo(root, with_all_required=True)
        out_zip = root / "reports/phase15/pack.zip"
        out_json = root / "reports/phase15/pack.json"
        out_md = root / "reports/phase15/pack.md"
        rc = pack.main(
            [
                "--repo-root",
                str(root),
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
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_phase15_compliance_evidence_pack_strict_fails_on_missing_required() -> None:
    root = _new_test_root()
    try:
        _seed_repo(root, with_all_required=False)
        out_zip = root / "reports/phase15/pack.zip"
        out_json = root / "reports/phase15/pack.json"
        out_md = root / "reports/phase15/pack.md"
        rc = pack.main(
            [
                "--repo-root",
                str(root),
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
    finally:
        shutil.rmtree(root, ignore_errors=True)

