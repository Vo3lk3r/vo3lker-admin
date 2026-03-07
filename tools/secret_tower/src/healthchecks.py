"""Environment-only health checks for known key ecosystems."""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from .utils import mask_secret, sha256_fingerprint, utc_now_iso


def _shape_ok(name: str, value: str) -> bool:
    if not value:
        return False
    rules: dict[str, str] = {
        "OPENAI_API_KEY": r"^sk-[A-Za-z0-9]{20,}$",
        "TELEGRAM_BOT_TOKEN": r"^\d{6,12}:[A-Za-z0-9_-]{30,}$",
        "GOOGLE_API_KEY": r"^AIza[0-9A-Za-z\-_]{35}$",
        "YOUTUBE_API_KEY": r"^AIza[0-9A-Za-z\-_]{35}$",
        "YOUTUBE_CLIENT_ID": r"^[0-9]+-[A-Za-z0-9_\-]+\.apps\.googleusercontent\.com$",
        "GITHUB_TOKEN": r"^(ghp_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{20,}|[0-9a-f]{40})$",
    }
    pattern = rules.get(name)
    if not pattern:
        return True
    return re.match(pattern, value) is not None


def _request_get(url: str, headers: dict[str, str] | None = None, timeout: int = 12) -> tuple[int, str]:
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status, resp.read(512).decode("utf-8", errors="replace")


def _check_openai(network_on: bool, dry_run: bool) -> dict:
    name = "OPENAI_API_KEY"
    val = os.getenv(name, "")
    if not val:
        return {"name": "openai", "status": "skip", "network_used": False, "hint": "OPENAI_API_KEY nicht gesetzt"}

    row = {
        "name": "openai",
        "masked": mask_secret(val),
        "fingerprint_sha256": sha256_fingerprint(val),
        "shape_ok": _shape_ok(name, val),
        "network_used": False,
    }

    if not row["shape_ok"]:
        row.update({"status": "warn", "hint": "Format von OPENAI_API_KEY wirkt unplausibel"})
        return row

    if dry_run or not network_on:
        row.update({"status": "ok", "hint": "Dry-Run: nur Format validiert"})
        return row

    try:
        status, _ = _request_get(
            "https://api.openai.com/v1/models",
            headers={"Authorization": f"Bearer {val}"},
        )
        row["network_used"] = True
        if status == 200:
            row.update({"status": "ok", "hint": "API erreichbar"})
        else:
            row.update({"status": "warn", "hint": f"Unerwarteter HTTP-Status: {status}"})
    except urllib.error.HTTPError as e:
        row["network_used"] = True
        row.update({"status": "fail", "hint": f"HTTP-Fehler: {e.code}"})
    except Exception as e:  # noqa: BLE001
        row["network_used"] = True
        row.update({"status": "warn", "hint": f"Netzwerkfehler: {type(e).__name__}"})
    return row


def _check_telegram(network_on: bool, dry_run: bool) -> dict:
    name = "TELEGRAM_BOT_TOKEN"
    val = os.getenv(name, "")
    if not val:
        return {"name": "telegram", "status": "skip", "network_used": False, "hint": "TELEGRAM_BOT_TOKEN nicht gesetzt"}

    row = {
        "name": "telegram",
        "masked": mask_secret(val),
        "fingerprint_sha256": sha256_fingerprint(val),
        "shape_ok": _shape_ok(name, val),
        "network_used": False,
    }

    if not row["shape_ok"]:
        row.update({"status": "warn", "hint": "Token-Format wirkt unplausibel"})
        return row

    if dry_run or not network_on:
        row.update({"status": "ok", "hint": "Dry-Run: nur Format validiert"})
        return row

    try:
        status, _ = _request_get(f"https://api.telegram.org/bot{val}/getMe")
        row["network_used"] = True
        if status == 200:
            row.update({"status": "ok", "hint": "getMe erfolgreich"})
        else:
            row.update({"status": "warn", "hint": f"Unerwarteter HTTP-Status: {status}"})
    except urllib.error.HTTPError as e:
        row["network_used"] = True
        row.update({"status": "fail", "hint": f"HTTP-Fehler: {e.code}"})
    except Exception as e:  # noqa: BLE001
        row["network_used"] = True
        row.update({"status": "warn", "hint": f"Netzwerkfehler: {type(e).__name__}"})
    return row


def _check_google_youtube(network_on: bool, dry_run: bool) -> dict:
    keys = [
        "GOOGLE_API_KEY",
        "YOUTUBE_API_KEY",
        "YOUTUBE_CLIENT_ID",
        "YOUTUBE_CLIENT_SECRET",
        "YOUTUBE_REFRESH_TOKEN",
    ]
    present = {k: os.getenv(k, "") for k in keys if os.getenv(k)}
    if not present:
        return {
            "name": "google_youtube",
            "status": "skip",
            "network_used": False,
            "hint": "Keine relevanten Google/YouTube-Variablen gesetzt",
        }

    all_shapes_ok = all(_shape_ok(k, v) for k, v in present.items())
    masked_parts = [f"{k}:{mask_secret(v)}" for k, v in present.items()]
    fp = sha256_fingerprint("|".join(f"{k}={v}" for k, v in sorted(present.items())))

    row = {
        "name": "google_youtube",
        "masked": "; ".join(masked_parts),
        "fingerprint_sha256": fp,
        "network_used": False,
    }

    if not all_shapes_ok:
        row.update({"status": "warn", "hint": "Mindestens ein Wert hat ein unplausibles Format"})
        return row

    if dry_run or not network_on:
        row.update({"status": "ok", "hint": "Dry-Run: nur Presence/Format geprüft"})
        return row

    api_key = present.get("YOUTUBE_API_KEY") or present.get("GOOGLE_API_KEY")
    if api_key:
        try:
            params = urllib.parse.urlencode({"part": "snippet", "hl": "de", "key": api_key})
            status, _ = _request_get(f"https://www.googleapis.com/youtube/v3/i18nLanguages?{params}")
            row["network_used"] = True
            if status == 200:
                row.update({"status": "ok", "hint": "YouTube Data API erreichbar"})
            else:
                row.update({"status": "warn", "hint": f"Unerwarteter HTTP-Status: {status}"})
        except urllib.error.HTTPError as e:
            row["network_used"] = True
            row.update({"status": "warn", "hint": f"HTTP-Fehler: {e.code}"})
        except Exception as e:  # noqa: BLE001
            row["network_used"] = True
            row.update({"status": "warn", "hint": f"Netzwerkfehler: {type(e).__name__}"})
    else:
        row.update({"status": "skip", "hint": "Kein API-Key gesetzt; OAuth-Flow wird bewusst nicht automatisch gestartet"})
    return row


def _check_github(network_on: bool, dry_run: bool) -> dict:
    name = "GITHUB_TOKEN"
    val = os.getenv(name, "")
    if not val:
        return {"name": "github", "status": "skip", "network_used": False, "hint": "GITHUB_TOKEN nicht gesetzt"}

    row = {
        "name": "github",
        "masked": mask_secret(val),
        "fingerprint_sha256": sha256_fingerprint(val),
        "shape_ok": _shape_ok(name, val),
        "network_used": False,
    }

    if not row["shape_ok"]:
        row.update({"status": "warn", "hint": "Format von GITHUB_TOKEN wirkt unplausibel"})
        return row

    if dry_run or not network_on:
        row.update({"status": "ok", "hint": "Dry-Run: nur Format validiert"})
        return row

    try:
        status, _ = _request_get(
            "https://api.github.com/user",
            headers={"Authorization": f"Bearer {val}", "User-Agent": "vo3lk3r-secrets-audit"},
        )
        row["network_used"] = True
        if status == 200:
            row.update({"status": "ok", "hint": "API erreichbar"})
        else:
            row.update({"status": "warn", "hint": f"Unerwarteter HTTP-Status: {status}"})
    except urllib.error.HTTPError as e:
        row["network_used"] = True
        row.update({"status": "fail", "hint": f"HTTP-Fehler: {e.code}"})
    except Exception as e:  # noqa: BLE001
        row["network_used"] = True
        row.update({"status": "warn", "hint": f"Netzwerkfehler: {type(e).__name__}"})
    return row


def run_health_checks(*, network_mode: str = "off") -> dict:
    network_on = network_mode.lower() == "on"
    dry_run = not network_on

    checks = [
        _check_openai(network_on=network_on, dry_run=dry_run),
        _check_google_youtube(network_on=network_on, dry_run=dry_run),
        _check_telegram(network_on=network_on, dry_run=dry_run),
        _check_github(network_on=network_on, dry_run=dry_run),
    ]

    summary = {"total": len(checks), "ok": 0, "warn": 0, "fail": 0, "skip": 0}
    for c in checks:
        status = c.get("status", "skip")
        if status in summary:
            summary[status] += 1
        else:
            summary["skip"] += 1

    return {
        "generated_at": utc_now_iso(),
        "network_mode": "on" if network_on else "off",
        "dry_run": dry_run,
        "checks": checks,
        "summary": summary,
    }


def write_health_json(data: dict, out_path: str) -> None:
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
