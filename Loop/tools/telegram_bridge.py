from __future__ import annotations

import json
import os
import subprocess
import time
import urllib.parse
import urllib.request
from pathlib import Path

from tools._cfg import load_json
from tools._cfg import repo_root as repo_root_from_paths

PACK_ROOT = Path(__file__).resolve().parents[1]


def api_url(token: str, method: str, params: dict | None = None) -> str:
    base = f"https://api.telegram.org/bot{token}/{method}"
    if params:
        return base + "?" + urllib.parse.urlencode(params)
    return base


def http_get(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def send_message(token: str, chat_id: str, text: str):
    http_get(api_url(token, "sendMessage", {"chat_id": chat_id, "text": text}))


def safe_text(s: str, limit: int = 3500) -> str:
    return s if len(s) <= limit else (s[:limit] + "…")


def risk_level(r: str) -> int:
    try:
        return int(str(r).upper().replace("R", "").strip())
    except Exception:
        return 99


def main():
    paths = load_json("paths.json")
    repo_root = repo_root_from_paths(paths)
    cfg = load_json("telegram.json")
    token = os.environ.get(cfg.get("token_env", "TELEGRAM_BOT_TOKEN")) or cfg.get("token", "")
    chat_id = os.environ.get(cfg.get("chat_id_env", "TELEGRAM_CHAT_ID")) or cfg.get("chat_id", "")
    pin_required = bool(cfg.get("pin_required", True))
    pin = os.environ.get(cfg.get("pin_env", "TELEGRAM_PIN")) or str(cfg.get("pin", ""))
    poll = int(cfg.get("poll_seconds", 3))
    allowed = set(cfg.get("allowed_commands", ["/status", "/menu", "/start", "/stop", "/help"]))
    if not token or "<PASTE" in token:
        raise RuntimeError("Telegram token missing.")
    if not chat_id or "<PASTE" in chat_id:
        raise RuntimeError("Telegram chat_id missing.")
    offset = 0
    send_message(token, chat_id, "VO3LK3R Bridge READY. /help")
    while True:
        upd = http_get(api_url(token, "getUpdates", {"timeout": 25, "offset": offset}))
        for u in upd.get("result", []):
            offset = max(offset, u.get("update_id", 0) + 1)
            msg = u.get("message") or {}
            text = (msg.get("text") or "").strip()
            from_chat = str((msg.get("chat") or {}).get("id", ""))
            if from_chat != str(chat_id) or not text:
                continue
            parts = text.split()
            cmd = parts[0]
            if cmd not in allowed:
                send_message(token, chat_id, "Blocked.")
                continue
            if cmd in ("/start", "/stop") and pin_required:
                if len(parts) < 3:
                    send_message(token, chat_id, "PIN required. /start <id> <pin> | /stop <pin>")
                    continue
                if parts[-1] != pin:
                    send_message(token, chat_id, "PIN wrong.")
                    continue
            if cmd == "/help":
                send_message(token, chat_id, "/menu | /status | /start <id> <pin> | /stop <pin>")
                continue
            if cmd == "/stop":
                (repo_root / "AUTOPILOT_OFF").write_text("", encoding="utf-8")
                send_message(token, chat_id, "SAFE STOP aktiviert.")
                continue
            if cmd == "/status":
                state = PACK_ROOT / "state" / "supervisor_state.json"
                send_message(
                    token,
                    chat_id,
                    safe_text(state.read_text(encoding="utf-8", errors="ignore")) if state.exists() else "Kein state.",
                )
                continue
            if cmd == "/menu":
                agents_cfg = load_json("agents.json")
                lines = ["AGENTEN:"]
                for a in agents_cfg.get("agents", []):
                    lines.append(f"{a.get('id')}: [{a.get('area')}] {a.get('risk')} {a.get('name')}")
                send_message(token, chat_id, safe_text("\n".join(lines)))
                continue
            if cmd == "/start":
                if (repo_root / "AUTOPILOT_OFF").exists():
                    send_message(token, chat_id, "SAFE STOP aktiv.")
                    continue
                agent_id = parts[1]
                agents_cfg = load_json("agents.json")
                a = next((x for x in agents_cfg.get("agents", []) if str(x.get("id")) == str(agent_id)), None)
                if not a:
                    send_message(token, chat_id, "Unbekannte ID.")
                    continue
                risk = str(a.get("risk", "R2"))
                if risk_level(risk) >= 3 and not (repo_root / "APPROVE_GATE_C").exists():
                    send_message(token, chat_id, f"BLOCKED Gate-C: {risk}.")
                    continue
                use_wt = bool(paths.get("use_windows_terminal", True))
                wt = paths.get("wt", "wt")
                cmd_str = " ".join(a.get("command", []))
                if use_wt:
                    subprocess.Popen(
                        [
                            wt,
                            "-w",
                            "0",
                            "new-tab",
                            "--title",
                            f"VO3LK3R — {a.get('name')}",
                            "cmd",
                            "/k",
                            f'cd /d "{repo_root}" && {cmd_str}',
                        ]
                    )
                else:
                    subprocess.Popen(["cmd", "/k", f'cd /d "{repo_root}" && {cmd_str}'])
                send_message(token, chat_id, f"Started: {agent_id}")
                continue
        time.sleep(poll)


if __name__ == "__main__":
    raise SystemExit(main())
