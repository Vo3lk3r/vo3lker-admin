from __future__ import annotations

import json
from pathlib import Path

from tools.youtube_oauth_oneclick import _build_auth_url, _load_client, _upsert_env_value


def test_oneclick_load_client(tmp_path: Path) -> None:
    p = tmp_path / "client.json"
    p.write_text(
        json.dumps(
            {
                "installed": {
                    "client_id": "id.apps.googleusercontent.com",
                    "client_secret": "sec",
                    "redirect_uris": ["http://localhost:8765/callback"],
                }
            }
        ),
        encoding="utf-8",
    )
    client_id, client_secret, redirect_uri = _load_client(p)
    assert client_id == "id.apps.googleusercontent.com"
    assert client_secret == "sec"
    assert redirect_uri == "http://localhost:8765/callback"


def test_oneclick_auth_url_has_offline_and_prompt() -> None:
    url = _build_auth_url(
        "id.apps.googleusercontent.com",
        "http://localhost:8765/callback",
        "https://www.googleapis.com/auth/youtube.upload",
        "s1",
    )
    assert "access_type=offline" in url
    assert "prompt=consent" in url
    assert "state=s1" in url


def test_oneclick_env_upsert(tmp_path: Path) -> None:
    p = tmp_path / "env.ps1"
    _upsert_env_value(p, "YOUTUBE_REFRESH_TOKEN", "abc")
    _upsert_env_value(p, "YOUTUBE_REFRESH_TOKEN", "def")
    content = p.read_text(encoding="utf-8")
    assert '$env:YOUTUBE_REFRESH_TOKEN="def"' in content
    assert '$env:YOUTUBE_REFRESH_TOKEN="abc"' not in content
