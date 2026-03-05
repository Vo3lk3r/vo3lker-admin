from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
RELEASES_DIR = ROOT / "04_OUTPUT" / "releases"
LATEST_JSON = ROOT / "01_CORE" / "release" / "latest.json"
LATEST_ZIP = RELEASES_DIR / "latest.zip"
LOG_FILE = ROOT / "01_CORE" / "monitoring" / "logs" / "latest_release.log"

ZIP_PATTERN = re.compile(r"^vo3lkr_release_(\d{8}_\d{4})\.zip$", re.IGNORECASE)


def _iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def _log(event: str, payload: dict[str, Any]) -> None:
    _append_jsonl(LOG_FILE, {"time": _iso_now(), "event": event, "payload": payload})


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _find_latest_release_zip(releases_dir: Path) -> Path:
    if not releases_dir.exists():
        raise FileNotFoundError(f"Releases directory missing: {releases_dir}")

    candidates: list[tuple[str, Path]] = []
    fallback: list[Path] = []

    for entry in releases_dir.iterdir():
        if not entry.is_file():
            continue
        if entry.name.lower() == "latest.zip":
            continue
        match = ZIP_PATTERN.match(entry.name)
        if match:
            candidates.append((match.group(1), entry))
        elif entry.name.lower().startswith("vo3lkr_release_") and entry.suffix.lower() == ".zip":
            fallback.append(entry)

    if candidates:
        candidates.sort(key=lambda item: item[0], reverse=True)
        return candidates[0][1]

    if fallback:
        fallback.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        return fallback[0]

    raise FileNotFoundError("No release ZIP matching vo3lkr_release_*.zip found")


def update_latest(releases_dir: Path = RELEASES_DIR) -> dict[str, Any]:
    releases_dir.mkdir(parents=True, exist_ok=True)
    latest_zip = _find_latest_release_zip(releases_dir)

    sha256 = _sha256_file(latest_zip)
    created_at = _iso_now()

    latest_payload = {
        "latest_zip": str(latest_zip),
        "created_at": created_at,
        "sha256": sha256,
    }

    LATEST_JSON.parent.mkdir(parents=True, exist_ok=True)
    LATEST_JSON.write_text(json.dumps(latest_payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    shutil.copy2(latest_zip, LATEST_ZIP)

    result = {
        "ok": True,
        "latest_zip": str(latest_zip),
        "latest_copy": str(LATEST_ZIP),
        "created_at": created_at,
        "sha256": sha256,
    }
    _log("latest_release_updated", result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Update latest VO3LK3R release pointer")
    parser.add_argument("--releases-dir", default=str(RELEASES_DIR))
    args = parser.parse_args()

    try:
        result = update_latest(Path(args.releases_dir))
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0
    except Exception as exc:
        error = {"ok": False, "error": str(exc)}
        _log("latest_release_update_failed", error)
        print(json.dumps(error, ensure_ascii=True, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
