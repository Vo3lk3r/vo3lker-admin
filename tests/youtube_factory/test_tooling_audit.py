from __future__ import annotations

from tools.tooling_audit import _build


def test_tooling_audit_has_ffmpeg_source() -> None:
    payload = _build()
    assert "ffmpeg_source" in payload
    assert payload["ffmpeg_source"] in {"system_path", "pinned_env", "imageio_ffmpeg", "missing"}
