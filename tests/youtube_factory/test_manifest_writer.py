from __future__ import annotations

import json
from pathlib import Path

from youtube_factory.utils.manifest import write_run_manifest


def test_write_run_manifest(tmp_path: Path) -> None:
    out = tmp_path / "run_manifest.json"
    payload = {"run_id": "x1", "checks": {"qa_passed": True}}
    write_run_manifest(out, payload)
    saved = json.loads(out.read_text(encoding="utf-8"))
    assert saved["run_id"] == "x1"
    assert saved["checks"]["qa_passed"] is True
