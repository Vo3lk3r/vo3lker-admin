from __future__ import annotations

import json
from pathlib import Path

from tools.gitguardian_autopilot.guardian import Guardian


def _make_repo(tmp_path: Path) -> Guardian:
    (tmp_path / ".git").mkdir(parents=True, exist_ok=True)
    return Guardian(tmp_path)


def test_status_writes_standard_audit_fields(tmp_path: Path) -> None:
    g = _make_repo(tmp_path)
    assert g.cmd_status() == 0
    status_path, _ = g._today_paths()
    data = json.loads(status_path.read_text(encoding="utf-8"))
    for key in ["zeit", "aktion", "ergebnis", "risiko", "naechste_schritte", "modus", "git"]:
        assert key in data
    assert isinstance(data["naechste_schritte"], list)
