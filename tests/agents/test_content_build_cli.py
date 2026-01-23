from __future__ import annotations

import csv
import sys
from pathlib import Path

from src import content_build


def _write_queue(path: Path) -> None:
    rows = [
        {
            "id": "c1",
            "status": "new",
            "title": "Title 1",
            "hook": "hook1",
            "beats": "beats1",
            "cta": "cta1",
            "hashtags": "tag1",
            "length_s": "30",
            "platform": "yt",
            "format": "short",
        },
        {
            "id": "c2",
            "status": "ready",
            "title": "Title 2",
            "hook": "hook2",
            "beats": "beats2",
            "cta": "cta2",
            "hashtags": "tag2",
            "length_s": "45",
            "platform": "yt",
            "format": "short",
        },
    ]
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def test_content_build_main_processes_queue(tmp_path, monkeypatch):
    ssot_root = tmp_path / "ssot"
    registers = ssot_root / "registers"
    registers.mkdir(parents=True)
    queue_path = registers / "content_queue.csv"
    _write_queue(queue_path)

    out_dir = tmp_path / "out"

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "content_build",
            "--ssot-root",
            str(ssot_root),
            "--next",
            "--out",
            str(out_dir),
        ],
    )
    content_build.main()

    # Rebuild the ready item explicitly
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "content_build",
            "--ssot-root",
            str(ssot_root),
            "--id",
            "c2",
            "--out",
            str(out_dir),
            "--rebuild",
        ],
    )
    content_build.main()

    rows = list(csv.DictReader(queue_path.open("r", encoding="utf-8")))
    statuses = {row["id"]: row.get("status") for row in rows}
    assert statuses["c1"] == "ready"
    assert statuses["c2"] == "ready"

    artifact = out_dir / "content" / "c1" / "metadata.json"
    assert artifact.exists()
