from __future__ import annotations

import argparse
import json
import secrets
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

AUTH_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _load_client(path: Path) -> tuple[str, str, str]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    section = payload.get("installed") or payload.get("web")
    if not isinstance(section, dict):
        raise ValueError("OAuth section missing. Expected 'installed' or 'web'.")
    client_id = str(section.get("client_id", "")).strip()
    client_secret = str(section.get("client_secret", "")).strip()
    redirect_uris = section.get("redirect_uris", []) or []
    redirect_uri = str(redirect_uris[0]).strip() if redirect_uris else "http://localhost"
    if not client_id or not client_secret:
        raise ValueError("client_id/client_secret missing in client JSON.")
    return client_id, client_secret, redirect_uri


def _build_auth_url(client_id: str, redirect_uri: str, scopes: str, state: str) -> str:
    query = urlencode(
        {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": scopes,
            "access_type": "offline",
            "prompt": "consent",
            "include_granted_scopes": "true",
            "state": state,
        }
    )
    return f"{AUTH_ENDPOINT}?{query}"


def _exchange_code(client_id: str, client_secret: str, redirect_uri: str, auth_code: str) -> dict[str, object]:
    data = urlencode(
        {
            "code": auth_code.strip(),
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        }
    ).encode("utf-8")
    req = Request(TOKEN_ENDPOINT, data=data, headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urlopen(req, timeout=30) as resp:
        body = resp.read().decode("utf-8")
    return json.loads(body)


def _upsert_env_value(path: Path, key: str, value: str) -> None:
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    prefix = f'$env:{key}="'
    out: list[str] = []
    replaced = False
    for line in lines:
        if line.startswith(prefix):
            out.append(f'$env:{key}="{value}"')
            replaced = True
        else:
            out.append(line)
    if not replaced:
        out.append(f'$env:{key}="{value}"')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out).rstrip() + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate YouTube OAuth URL and fetch refresh token.")
    parser.add_argument("--client-json", required=True, help="OAuth client JSON path (inside repo).")
    parser.add_argument("--auth-code", default="", help="Authorization code from browser callback.")
    parser.add_argument("--scopes", default="https://www.googleapis.com/auth/youtube.upload")
    parser.add_argument("--token-out", default="output/autopilot/youtube_refresh_token.local.txt")
    parser.add_argument("--env-script", default="output/autopilot/youtube_env.ps1")
    args = parser.parse_args()

    root = _repo_root()
    client_path = (root / args.client_json).resolve()
    if not client_path.exists():
        raise FileNotFoundError(f"Client JSON not found: {client_path}")
    if root not in client_path.parents and client_path != root:
        raise ValueError(f"Client JSON must be inside repo: {root}")

    client_id, client_secret, redirect_uri = _load_client(client_path)
    state = secrets.token_urlsafe(18)
    auth_url = _build_auth_url(client_id, redirect_uri, args.scopes, state)

    if not args.auth_code.strip():
        print("Open this URL in your browser, grant access, then rerun with --auth-code:")
        print(auth_url)
        print(f"redirect_uri={redirect_uri}")
        return 0

    token_payload = _exchange_code(client_id, client_secret, redirect_uri, args.auth_code)
    refresh_token = str(token_payload.get("refresh_token", "")).strip()
    if not refresh_token:
        raise RuntimeError(
            "No refresh_token returned. Ensure consent flow used prompt=consent and access_type=offline."
        )

    token_out = root / args.token_out
    token_out.parent.mkdir(parents=True, exist_ok=True)
    token_out.write_text(refresh_token, encoding="utf-8")

    env_path = root / args.env_script
    _upsert_env_value(env_path, "YOUTUBE_CLIENT_ID", client_id)
    _upsert_env_value(env_path, "YOUTUBE_CLIENT_SECRET", client_secret)
    _upsert_env_value(env_path, "YOUTUBE_REFRESH_TOKEN", refresh_token)

    summary = {
        "token_saved": str(token_out.relative_to(root)),
        "env_updated": str(env_path.relative_to(root)),
        "has_refresh_token": True,
    }
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
