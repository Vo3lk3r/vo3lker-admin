from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from tools.telegram_runtime import get_allowed_chat_ids, get_updates, send_telegram_message
except ModuleNotFoundError:
    from telegram_runtime import get_allowed_chat_ids, get_updates, send_telegram_message


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _save_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def _latest_master_summary(root: Path) -> dict[str, Any]:
    master = root / "output" / "autopilot" / "master"
    if not master.exists():
        return {}
    dirs = [d for d in master.iterdir() if d.is_dir()]
    dirs.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    for d in dirs:
        p = d / "summary.json"
        if p.exists():
            return _load_json(p, {})
    return {}


def _latest_master_summary_by_mode(root: Path, mode: str) -> dict[str, Any]:
    target = (mode or "").strip().lower()
    master = root / "output" / "autopilot" / "master"
    if not master.exists():
        return {}
    dirs = [d for d in master.iterdir() if d.is_dir()]
    dirs.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    for d in dirs:
        p = d / "summary.json"
        if not p.exists():
            continue
        data = _load_json(p, {})
        if str(data.get("mode", "")).strip().lower() == target:
            return data
    return {}


def _latest_docker_health(root: Path) -> dict[str, Any]:
    return _load_json(root / "output" / "autopilot" / "docker_health" / "latest_summary.json", {})


def _run_detached(cmd: list[str], cwd: Path) -> dict[str, Any]:
    try:
        subprocess.Popen(cmd, cwd=str(cwd), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)  # noqa: S603
        return {"ok": True, "cmd": cmd}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc), "cmd": cmd}


def _read_lock_state(root: Path) -> dict[str, Any]:
    lock_path = root / "output" / "autopilot" / "master.lock"
    if not lock_path.exists():
        return {"has_lock": False}
    payload = _load_json(lock_path, {})
    pid = int(payload.get("pid", 0) or 0)
    heartbeat_raw = str(payload.get("last_heartbeat_at", "")).strip()
    age_sec = 10**9
    if heartbeat_raw:
        try:
            hb = datetime.fromisoformat(heartbeat_raw.replace("Z", "+00:00"))
            now = datetime.now(timezone.utc)
            age_sec = max(0.0, (now - hb.astimezone(timezone.utc)).total_seconds())
        except Exception:
            age_sec = 10**9
    alive = False
    if pid > 0:
        try:
            os.kill(pid, 0)
            alive = True
        except Exception:
            alive = False
    return {
        "has_lock": True,
        "run_id": str(payload.get("run_id", "")),
        "mode": str(payload.get("mode", "")),
        "pid": pid,
        "age_sec": age_sec,
        "alive": alive,
    }


def _format_status(root: Path) -> str:
    master = _latest_master_summary(root)
    docker = _latest_docker_health(root)
    master_status = str(master.get("status", "unknown"))
    master_mode = str(master.get("mode", "n/a"))
    master_ok = int(master.get("ok_steps", 0))
    master_fail = int(master.get("failed_steps", 0))
    docker_ok = bool(docker.get("ok", False))
    return (
        "VO3LK3R | STATUS\n"
        f"Autopilot: {master_status} (mode={master_mode}, ok={master_ok}, fail={master_fail})\n"
        f"Docker Health: {'OK' if docker_ok else 'FAIL'}\n"
        f"Zeit: {_utc_now()}"
    )


def _workflow_snapshot(root: Path) -> str:
    pr = _load_json(root / "output" / "autopilot" / "publish_readiness_soft.json", {})
    if not pr:
        pr = _load_json(root / "output" / "autopilot" / "publish_readiness.json", {})
    lg = _load_json(root / "output" / "autopilot" / "live_signal_gate.json", {})
    fc = _load_json(root / "output" / "autopilot" / "final_cut_gate.json", {})
    return (
        "VO3LK3R | WORKFLOW\n"
        f"publish_ready_rate={pr.get('publish_ready_rate', 'n/a')} live_ready_rate={pr.get('live_ready_rate', 'n/a')}\n"
        f"live_signal={lg.get('decision', 'n/a')} (ok={lg.get('ok', 'n/a')})\n"
        f"final_cut={fc.get('decision', 'n/a')} readiness={fc.get('final_cut_readiness', 'n/a')}"
    )


def _recommendation_text(root: Path) -> str:
    s = _latest_master_summary(root)
    rec = str(s.get("recommendation", "")).strip() or "inspect_latest_summary"
    mode = str(s.get("mode", "n/a"))
    status = str(s.get("status", "unknown"))
    return f"VO3LK3R | EMPFEHLUNG\nstatus={status} mode={mode}\nnext={rec}"


def _approval_update(root: Path, code: str, request_id: str) -> str:
    pending_path = root / "output" / "autopilot" / "approvals_pending.json"
    history_path = root / "output" / "autopilot" / "approvals_history.jsonl"
    payload = _load_json(pending_path, {"requests": []})
    requests = payload.get("requests", [])
    if not isinstance(requests, list):
        requests = []
    target = None
    for r in requests:
        if str(r.get("request_id", "")) == request_id:
            target = r
            break
    if target is None:
        return f"⚠️ Approval ID nicht gefunden: {request_id}"

    if code == "A":
        target["status"] = "approved"
    elif code == "B":
        target["status"] = "approved_with_limits"
    else:
        target["status"] = "denied"
    target["updated_at"] = _utc_now()
    _save_json(pending_path, payload)

    with history_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(target, ensure_ascii=False) + "\n")

    cmd = ""
    if target["status"].startswith("approved"):
        cmd = str(target.get("on_approve_cmd", "")).strip()
    elif target["status"] == "denied":
        cmd = str(target.get("on_deny_cmd", "")).strip()
    if cmd:
        try:
            parsed = shlex.split(cmd, posix=False)
            _run_detached(parsed, cwd=root)
        except Exception:
            pass
    return f"🛂 Approval {target['status']} gesetzt für {request_id}"


def _is_privileged(low_cmd: str, raw_cmd: str) -> bool:
    if low_cmd.startswith("/run "):
        return True
    if low_cmd.startswith("/digest"):
        return True
    if low_cmd.startswith("/gates"):
        return True
    if low_cmd.startswith("/approve latest"):
        return True
    parts = raw_cmd.strip().split()
    return len(parts) >= 2 and parts[0].upper() in {"A", "B", "C"}


def _handle_command(text: str, root: Path, chat_id: str, allowed_chat_ids: set[str]) -> str:
    norm = text.strip()
    low = norm.lower()

    if _is_privileged(low, norm) and chat_id not in allowed_chat_ids:
        return "⛔ Nicht autorisiert für diesen Befehl."

    if low.startswith("/status"):
        return _format_status(root)
    if low.startswith("/workflow"):
        return _workflow_snapshot(root)
    if low.startswith("/recommend"):
        return _recommendation_text(root)
    if low.startswith("/latest_daily"):
        s = _latest_master_summary_by_mode(root, "daily")
        if not s:
            return "⚠️ Kein Daily-Run mit Summary gefunden."
        return (
            "🗓️ Latest Daily\n"
            f"run_id={s.get('run_id','n/a')}\n"
            f"status={s.get('status','unknown')} ok={s.get('ok_steps','n/a')} fail={s.get('failed_steps','n/a')}\n"
            f"recommendation={s.get('recommendation','n/a')}"
        )
    if low.startswith("/latest_batch"):
        s = _latest_master_summary_by_mode(root, "batch")
        if not s:
            return "⚠️ Kein Batch-Run mit Summary gefunden."
        return (
            "📦 Latest Batch\n"
            f"run_id={s.get('run_id','n/a')}\n"
            f"status={s.get('status','unknown')} ok={s.get('ok_steps','n/a')} fail={s.get('failed_steps','n/a')}\n"
            f"recommendation={s.get('recommendation','n/a')}"
        )
    if low.startswith("/gates"):
        pr = _load_json(root / "output" / "autopilot" / "publish_readiness_soft.json", {})
        if not pr:
            pr = _load_json(root / "output" / "autopilot" / "publish_readiness.json", {})
        cg = _load_json(root / "output" / "autopilot" / "conversion_gate.json", {})
        lg = _load_json(root / "output" / "autopilot" / "live_signal_gate.json", {})
        fc = _load_json(root / "output" / "autopilot" / "final_cut_gate.json", {})
        return (
            "VO3LK3R | GATES\n"
            f"conversion: {cg.get('decision', 'n/a')} (ok={cg.get('ok', 'n/a')})\n"
            f"publish_ready_rate: {pr.get('publish_ready_rate', 'n/a')}\n"
            f"live_ready_rate: {pr.get('live_ready_rate', 'n/a')}\n"
            f"live_signal: {lg.get('decision', 'n/a')} (ok={lg.get('ok', 'n/a')})\n"
            f"final_cut: {fc.get('decision', 'n/a')} ({fc.get('final_cut_readiness', 'n/a')})"
        )
    if low.startswith("/gate_status"):
        return _handle_command("/gates", root, chat_id, allowed_chat_ids)
    if low.startswith("/digest"):
        digest = root / "output" / "autopilot" / "morning_digest.md"
        if not digest.exists():
            return "⚠️ Digest fehlt."
        lines = [ln for ln in digest.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip()]
        excerpt = "\n".join(lines[:18])
        return f"📬 Digest\n{excerpt}"
    if low.startswith("/run qa"):
        lock = _read_lock_state(root)
        if lock.get("has_lock") and lock.get("alive") and float(lock.get("age_sec", 10**9)) < 300:
            return (
                f"⏳ Bereits ein Run aktiv (mode={lock.get('mode')}, run_id={lock.get('run_id')}). "
                "Bitte warten oder zuerst Abschluss prüfen."
            )
        res = _run_detached(
            ["pwsh", "./tools/autopilot_master.ps1", "-Mode", "qa-only", "-Limit", "1"],
            cwd=root,
        )
        return "▶️ QA-Run gestartet." if res.get("ok") else f"❌ Start fehlgeschlagen: {res.get('error')}"
    if low.startswith("/run batch"):
        lock = _read_lock_state(root)
        if lock.get("has_lock") and lock.get("alive") and float(lock.get("age_sec", 10**9)) < 300:
            return (
                f"⏳ Bereits ein Run aktiv (mode={lock.get('mode')}, run_id={lock.get('run_id')}). "
                "Batch-Start wurde blockiert."
            )
        res = _run_detached(
            ["pwsh", "./tools/autopilot_sleep_safe.ps1", "-Limit", "1", "-TimeoutSeconds", "900", "-SkipSoftVerify"],
            cwd=root,
        )
        return "▶️ Batch-Safe-Run gestartet." if res.get("ok") else f"❌ Start fehlgeschlagen: {res.get('error')}"
    if low.startswith("/run recovery"):
        lock = _read_lock_state(root)
        if lock.get("has_lock") and lock.get("alive") and float(lock.get("age_sec", 10**9)) < 300:
            return (
                f"⏳ Bereits ein Run aktiv (mode={lock.get('mode')}, run_id={lock.get('run_id')}). "
                "Recovery-Start wurde blockiert."
            )
        res = _run_detached(
            ["pwsh", "./tools/autopilot_master.ps1", "-Mode", "recovery", "-Limit", "1"],
            cwd=root,
        )
        return "▶️ Recovery-Run gestartet." if res.get("ok") else f"❌ Start fehlgeschlagen: {res.get('error')}"
    if low.startswith("/approve latest"):
        dist = root / "dist"
        if not dist.exists():
            return "⚠️ dist fehlt."
        runs = [d for d in dist.iterdir() if d.is_dir() and d.name[:8].isdigit()]
        runs.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        if not runs:
            return "⚠️ Kein Run gefunden."
        latest = runs[0]
        checklist = latest / "FINAL_CUT_CHECKLIST.md"
        approval = latest / "FINAL_CUT_APPROVAL.json"
        if not checklist.exists():
            checklist.write_text(
                "# Final Cut Checklist\n\n"
                "- [x] Hook in first 3 seconds is clear and strong\n"
                "- [x] Voice sounds natural and intelligible\n"
                "- [x] Captions are readable on mobile\n"
                "- [x] Thumbnail headline and contrast are clear\n"
                "- [x] CTA in description + pinned comment is consistent\n"
                "- [x] No risky claims / policy violations\n"
                "- [x] Overall pacing feels professional\n",
                encoding="utf-8",
            )
        payload = {
            "approved": True,
            "reviewer": "jan.voelker",
            "reviewed_at": _utc_now(),
            "notes": "Approved via Telegram command",
        }
        approval.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return f"✅ FINAL_CUT freigegeben: {latest.name}"
    if low.startswith("/run daily"):
        lock = _read_lock_state(root)
        if lock.get("has_lock") and lock.get("alive") and float(lock.get("age_sec", 10**9)) < 300:
            return (
                f"⏳ Bereits ein Run aktiv (mode={lock.get('mode')}, run_id={lock.get('run_id')}). "
                "Daily-Start wurde blockiert."
            )
        res = _run_detached(
            ["pwsh", "./tools/workflow_one_command.ps1", "-Mode", "daily", "-Limit", "1"],
            cwd=root,
        )
        return "▶️ Daily-Workflow gestartet." if res.get("ok") else f"❌ Start fehlgeschlagen: {res.get('error')}"
    if low.startswith("/help"):
        return "Befehle: /status, /workflow, /recommend, /gates, /gate_status, /latest_daily, /latest_batch, /digest, /run qa, /run batch, /run recovery, /run daily, /approve latest, /help\nApproval: A <id>, B <id>, C <id>"

    parts = norm.split()
    if len(parts) >= 2 and parts[0].upper() in {"A", "B", "C"}:
        return _approval_update(root, parts[0].upper(), parts[1].strip())
    return "Unbekannter Befehl. Nutze /help."


def main() -> int:
    parser = argparse.ArgumentParser(description="Telegram command bot for VO3LK3R.")
    parser.add_argument("--state", default="output/autopilot/telegram_bot_state.json")
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--poll-timeout", type=int, default=15)
    parser.add_argument("--sleep", type=float, default=1.5)
    args = parser.parse_args()

    root = _repo_root()
    state_path = root / args.state
    state = _load_json(state_path, {"last_update_id": 0})
    last_update_id = int(state.get("last_update_id", 0))
    allowed_chat_ids = get_allowed_chat_ids()

    while True:
        upd = get_updates(offset=last_update_id + 1, timeout=max(1, int(args.poll_timeout)))
        if not upd.get("ok"):
            if args.once:
                return 2
            time.sleep(max(0.5, args.sleep))
            continue
        for item in upd.get("result", []) or []:
            update_id = int(item.get("update_id", 0))
            message = item.get("message", {}) or {}
            text = str(message.get("text", "")).strip()
            chat_id = str((message.get("chat") or {}).get("id", "")).strip()
            if text and chat_id:
                reply = _handle_command(text, root, chat_id=chat_id, allowed_chat_ids=allowed_chat_ids)
                send_telegram_message(reply, chat_id=chat_id)
            last_update_id = max(last_update_id, update_id)
        _save_json(state_path, {"last_update_id": last_update_id, "updated_at": _utc_now()})
        if args.once:
            break
        time.sleep(max(0.5, args.sleep))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
