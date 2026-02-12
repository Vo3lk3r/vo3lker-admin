from __future__ import annotations

import argparse
import json
import secrets
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse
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
    redirect_uri = str(redirect_uris[0]).strip() if redirect_uris else "http://localhost:8765/callback"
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


class _CallbackState:
    def __init__(self) -> None:
        self.event = threading.Event()
        self.code = ""
        self.state = ""
        self.error = ""


def _run_local_callback_server(redirect_uri: str, wait_timeout_sec: int) -> tuple[str, str]:
    parsed = urlparse(redirect_uri)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError(f"Unsupported redirect URI scheme: {redirect_uri}")
    host = parsed.hostname or "localhost"
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    callback_path = parsed.path or "/"
    state = _CallbackState()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            req = urlparse(self.path)
            if req.path != callback_path:
                self.send_response(404)
                self.end_headers()
                return
            query = parse_qs(req.query)
            state.code = (query.get("code") or [""])[0]
            state.state = (query.get("state") or [""])[0]
            state.error = (query.get("error") or [""])[0]

            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(
                b"<html><body><h2>VO3LK3R OAuth complete.</h2><p>You can close this tab now.</p></body></html>"
            )
            state.event.set()

        def log_message(self, format: str, *args: object) -> None:  # noqa: A003
            return

    httpd = HTTPServer((host, port), Handler)
    server_thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    server_thread.start()
    try:
        if not state.event.wait(timeout=wait_timeout_sec):
            raise TimeoutError(f"OAuth callback timeout after {wait_timeout_sec}s on {redirect_uri}")
        if state.error:
            raise RuntimeError(f"OAuth returned error: {state.error}")
        if not state.code:
            raise RuntimeError("No auth code received from OAuth callback.")
        return state.code, state.state
    finally:
        httpd.shutdown()
        httpd.server_close()
        server_thread.join(timeout=1)


def main() -> int:
    parser = argparse.ArgumentParser(description="One-click YouTube OAuth refresh-token bootstrap.")
    parser.add_argument("--client-json", required=True, help="OAuth client JSON path inside repo.")
    parser.add_argument("--scopes", default="https://www.googleapis.com/auth/youtube.upload")
    parser.add_argument("--cta-base-url", default="")
    parser.add_argument("--cta-default-path", default="/offer")
    parser.add_argument("--token-out", default="output/autopilot/youtube_refresh_token.local.txt")
    parser.add_argument("--env-script", default="output/autopilot/youtube_env.ps1")
    parser.add_argument("--timeout-sec", type=int, default=180)
    parser.add_argument("--no-open-browser", action="store_true")
    args = parser.parse_args()

    root = _repo_root()
    client_path = (root / args.client_json).resolve()
    if not client_path.exists():
        raise FileNotFoundError(f"Client JSON not found: {client_path}")
    if root not in client_path.parents and client_path != root:
        raise ValueError(f"Client JSON must be inside repo: {root}")

    client_id, client_secret, redirect_uri = _load_client(client_path)
    oauth_state = secrets.token_urlsafe(18)
    auth_url = _build_auth_url(client_id, redirect_uri, args.scopes, oauth_state)

    print(f"oauth_redirect_uri={redirect_uri}")
    print("Starting local callback listener...")
    if not args.no_open_browser:
        webbrowser.open(auth_url, new=2)
        print("Browser opened for Google consent.")
    else:
        print("Open this URL manually:")
        print(auth_url)

    code, received_state = _run_local_callback_server(redirect_uri, args.timeout_sec)
    if received_state and received_state != oauth_state:
        raise RuntimeError("OAuth state mismatch.")

    token_payload = _exchange_code(client_id, client_secret, redirect_uri, code)
    refresh_token = str(token_payload.get("refresh_token", "")).strip()
    if not refresh_token:
        raise RuntimeError("No refresh_token returned. Revoke app access and retry consent.")

    token_out = root / args.token_out
    token_out.parent.mkdir(parents=True, exist_ok=True)
    token_out.write_text(refresh_token, encoding="utf-8")

    env_path = root / args.env_script
    _upsert_env_value(env_path, "YOUTUBE_CLIENT_ID", client_id)
    _upsert_env_value(env_path, "YOUTUBE_CLIENT_SECRET", client_secret)
    _upsert_env_value(env_path, "YOUTUBE_REFRESH_TOKEN", refresh_token)
    if args.cta_base_url.strip():
        _upsert_env_value(env_path, "VO3LK3R_CTA_BASE_URL", args.cta_base_url.strip())
    if args.cta_default_path.strip():
        _upsert_env_value(env_path, "VO3LK3R_CTA_DEFAULT_PATH", args.cta_default_path.strip())

    summary = {
        "token_saved": str(token_out.relative_to(root)),
        "env_updated": str(env_path.relative_to(root)),
        "ready_for_autopilot": True,
    }
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
