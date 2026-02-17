from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _load_env_fallback(key: str) -> str:
    value = str(os.environ.get(key, "")).strip()
    if value:
        return value
    root = _repo_root()
    for env_name in (".env.secrets.local", ".env"):
        env_path = root / env_name
        if not env_path.exists():
            continue
        for line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            raw = line.strip()
            if not raw or raw.startswith("#") or "=" not in raw:
                continue
            k, v = raw.split("=", 1)
            if k.strip() == key:
                return v.strip().strip("'\"")
    return ""


def get_telegram_credentials() -> tuple[str, str]:
    token = _load_env_fallback("TELEGRAM_BOT_TOKEN")
    chat_id = _load_env_fallback("TELEGRAM_CHAT_ID")
    return token, chat_id


def get_env_value(key: str) -> str:
    return _load_env_fallback(key)


def get_allowed_chat_ids() -> set[str]:
    raw = _load_env_fallback("TELEGRAM_ALLOWED_CHAT_IDS")
    values = [x.strip() for x in raw.split(",") if x.strip()]
    if not values:
        _, default_chat = get_telegram_credentials()
        if default_chat:
            values = [default_chat]
    return set(values)


def send_telegram_message(text: str, chat_id: str | None = None) -> dict[str, Any]:
    token, default_chat = get_telegram_credentials()
    target_chat = str(chat_id or default_chat or "").strip()
    if not token or not target_chat:
        return {"ok": False, "error": "telegram_credentials_missing"}
    body = urllib.parse.urlencode({"chat_id": target_chat, "text": text}).encode("utf-8")
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            payload = json.loads(resp.read().decode("utf-8", errors="ignore"))
            return payload if isinstance(payload, dict) else {"ok": False, "error": "invalid_payload"}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}


def get_updates(offset: int | None = None, timeout: int = 10) -> dict[str, Any]:
    token, _ = get_telegram_credentials()
    if not token:
        return {"ok": False, "error": "telegram_token_missing"}
    params = {"timeout": int(timeout)}
    if offset is not None:
        params["offset"] = int(offset)
    url = f"https://api.telegram.org/bot{token}/getUpdates?{urllib.parse.urlencode(params)}"
    try:
        with urllib.request.urlopen(url, timeout=max(15, timeout + 5)) as resp:
            payload = json.loads(resp.read().decode("utf-8", errors="ignore"))
            return payload if isinstance(payload, dict) else {"ok": False, "error": "invalid_payload"}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}
