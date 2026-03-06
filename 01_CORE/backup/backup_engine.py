from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[2]
CONFIG_FILE = ROOT / "01_CORE" / "backup" / "backup_config.json"
BACKUP_LOG_JSON = ROOT / "01_CORE" / "backup" / "backup_log.json"
BACKUP_LOG_TXT = ROOT / "01_CORE" / "monitoring" / "logs" / "backup.log"
EXCLUDED_DIRS = {"03_ARCHIVE", "node_modules"}
EXCLUDED_SUFFIXES = {".tmp"}


def _now_iso8601() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def _append_text_log(event: str, payload: dict[str, Any]) -> None:
    BACKUP_LOG_TXT.parent.mkdir(parents=True, exist_ok=True)
    entry = {"time": _now_iso8601(), "event": event, "payload": payload}
    with BACKUP_LOG_TXT.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=True) + "\n")


def _append_json_log(payload: dict[str, Any]) -> None:
    rows = _read_json(BACKUP_LOG_JSON, [])
    if not isinstance(rows, list):
        rows = []
    rows.append(payload)
    _write_json(BACKUP_LOG_JSON, rows[-2000:])


def _load_config() -> dict[str, Any]:
    cfg = _read_json(CONFIG_FILE, {})
    if not isinstance(cfg, dict):
        raise ValueError("backup_config.json must be a JSON object")
    return cfg


def _is_excluded(source_root: Path, path: Path) -> bool:
    try:
        rel = path.relative_to(source_root)
    except ValueError:
        return True

    rel_text = str(rel).replace("\\", "/")
    if rel_text.startswith("04_OUTPUT/backups"):
        return True

    parts = set(rel.parts)
    if EXCLUDED_DIRS.intersection(parts):
        return True

    if path.suffix.lower() in EXCLUDED_SUFFIXES:
        return True

    return False


def create_backup() -> dict[str, Any]:
    cfg = _load_config()
    source = Path(str(cfg.get("source", ROOT))).resolve()
    destination = Path(str(cfg.get("destination", ROOT / "04_OUTPUT" / "backups"))).resolve()

    if source != ROOT:
        raise ValueError("source must be sandbox root")
    if destination != ROOT and ROOT not in destination.parents:
        raise ValueError("destination must stay inside sandbox root")

    destination.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    zip_path = destination / f"backup_{timestamp}.zip"

    file_count = 0
    skipped_files: list[dict[str, str]] = []
    with ZipFile(zip_path, mode="w", compression=ZIP_DEFLATED) as archive:
        for item in source.rglob("*"):
            if not item.is_file():
                continue
            if _is_excluded(source, item):
                continue
            arcname = str(item.relative_to(source)).replace("\\", "/")
            try:
                archive.write(item, arcname=arcname)
                file_count += 1
            except PermissionError as exc:
                skipped_files.append({"path": str(item), "reason": "permission_denied", "detail": str(exc)})
            except OSError as exc:
                skipped_files.append({"path": str(item), "reason": "os_error", "detail": str(exc)})

    result = {
        "time": _now_iso8601(),
        "source": str(source),
        "destination": str(destination),
        "backup_file": str(zip_path),
        "status": "success",
        "files": file_count,
        "skipped_files": skipped_files,
    }
    _append_json_log(result)
    _append_text_log("backup_created", result)
    return result


def run_loop() -> None:
    cfg = _load_config()
    interval_minutes = int(cfg.get("interval_minutes", 60))
    _append_text_log("backup_loop_start", {"interval_minutes": interval_minutes})
    last_backup_epoch = 0.0
    while True:
        now_epoch = time.time()
        elapsed_minutes = (now_epoch - last_backup_epoch) / 60.0
        if last_backup_epoch == 0.0 or elapsed_minutes >= interval_minutes:
            try:
                create_backup()
                last_backup_epoch = time.time()
            except Exception as exc:
                error_payload = {"time": _now_iso8601(), "status": "error", "error": str(exc)}
                _append_json_log(error_payload)
                _append_text_log("backup_error", error_payload)
        else:
            _append_text_log(
                "backup_wait",
                {
                    "interval_minutes": interval_minutes,
                    "elapsed_minutes": round(elapsed_minutes, 2),
                },
            )
        time.sleep(60)


def main() -> int:
    parser = argparse.ArgumentParser(description="VO3LK3R Backup Engine")
    parser.add_argument("--once", action="store_true", help="Create one backup and exit")
    args = parser.parse_args()

    if args.once:
        result = create_backup()
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0

    run_loop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
