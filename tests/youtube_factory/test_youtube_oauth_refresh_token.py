from __future__ import annotations

import json
from pathlib import Path

from tools.youtube_oauth_refresh_token import _build_auth_url, _load_client, _upsert_env_value


def test_load_client_from_installed_section(tmp_path: Path) -> None:
    p = tmp_path / "client.json"
    p.write_text(
        json.dumps(
            {
                "installed": {
                    "client_id": "abc.apps.googleusercontent.com",
                    "client_secret": "secret123",
                    "redirect_uris": ["http://localhost"],
                }
            }
        ),
        encoding="utf-8",
    )
    client_id, client_secret, redirect_uri = _load_client(p)
    assert client_id == "abc.apps.googleusercontent.com"
    assert client_secret == "secret123"
    assert redirect_uri == "http://localhost"


def test_build_auth_url_contains_offline_consent_flags() -> None:
    url = _build_auth_url(
        "abc.apps.googleusercontent.com",
        "http://localhost",
        "https://www.googleapis.com/auth/youtube.upload",
        "state123",
    )
    assert "access_type=offline" in url
    assert "prompt=consent" in url
    assert "response_type=code" in url
    assert "state=state123" in url


def test_upsert_env_value_replaces_existing_line(tmp_path: Path) -> None:
    env_file = tmp_path / "youtube_env.ps1"
    env_file.write_text('$env:YOUTUBE_REFRESH_TOKEN="old"\n', encoding="utf-8")
    _upsert_env_value(env_file, "YOUTUBE_REFRESH_TOKEN", "new-token")
    content = env_file.read_text(encoding="utf-8")
    assert '$env:YOUTUBE_REFRESH_TOKEN="new-token"' in content
    assert '$env:YOUTUBE_REFRESH_TOKEN="old"' not in content
