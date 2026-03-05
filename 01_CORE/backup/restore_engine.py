from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[2]
BACKUP_DIR = ROOT / "04_OUTPUT" / "backups"
SNAPSHOT_DIR = ROOT / "04_OUTPUT" / "restore_snapshots"
BACKUP_INDEX = ROOT / "01_CORE" / "backup" / "backup_index.json"
RESTORE_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "restore.log"

SNAPSHOT_EXCLUDE_DIRS = {"03_ARCHIVE", "node_modules", ".git", "__pycache__", "04_OUTPUT\\backups", "04_OUTPUT\\restore_snapshots"}
SNAPSHOT_EXCLUDE_SUFFIXES = {".tmp"}


def _now_iso8601() -> str:
    return datetime.now(timezone.utc).isoformat()


def _log(event: str, payload: dict[str, Any]) -> None:
    RESTORE_LOG.parent.mkdir(parents=True, exist_ok=True)
    row = {"time": _now_iso8601(), "event": event, "payload": payload}
    with RESTORE_LOG.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def _is_excluded_for_snapshot(path: Path) -> bool:
    rel = str(path).replace("/", "\\")
    for marker in SNAPSHOT_EXCLUDE_DIRS:
        if marker.lower() in rel.lower():
            return True
    return path.suffix.lower() in SNAPSHOT_EXCLUDE_SUFFIXES


def _safe_extract_zip(zip_path: Path, destination: Path) -> tuple[int, int]:
    extracted = 0
    overwritten = 0
    with ZipFile(zip_path, "r") as archive:
        for member in archive.infolist():
            name = member.filename.replace("\\", "/")
            target = (destination / name).resolve(strict=False)
            if target != ROOT and ROOT not in target.parents:
                raise ValueError(f"Unsafe zip entry blocked: {member.filename}")
            if target.exists() and target.is_file():
                overwritten += 1
            archive.extract(member, path=destination)
            extracted += 1
    return extracted, overwritten


def list_backups() -> list[Path]:
    if not BACKUP_DIR.exists():
        return []
    return sorted(BACKUP_DIR.glob("backup_*.zip"), key=lambda p: p.stat().st_mtime, reverse=True)


def list_backups_metadata() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for backup in list_backups():
        stat = backup.stat()
        rows.append(
            {
                "name": backup.name,
                "path": str(backup),
                "size": int(stat.st_size),
                "last_modified": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
            }
        )
    _write_json(
        BACKUP_INDEX,
        {
            "updated_at": _now_iso8601(),
            "backups": rows,
        },
    )
    return rows


def create_restore_snapshot() -> Path:
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    snapshot_name = f"snapshot_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.zip"
    snapshot_path = SNAPSHOT_DIR / snapshot_name

    count = 0
    with ZipFile(snapshot_path, mode="w", compression=ZIP_DEFLATED) as archive:
        for item in ROOT.rglob("*"):
            if not item.is_file():
                continue
            if _is_excluded_for_snapshot(item):
                continue
            arcname = str(item.relative_to(ROOT)).replace("\\", "/")
            archive.write(item, arcname=arcname)
            count += 1

    _log("restore_snapshot_created", {"snapshot": str(snapshot_path), "files": count})
    return snapshot_path


def restore_backup(backup_file: str, confirm: bool = False) -> dict[str, Any]:
    if not confirm:
        raise ValueError("Restore requires confirm=True")

    candidate = Path(backup_file)
    if not candidate.is_absolute():
        candidate = (BACKUP_DIR / candidate).resolve(strict=False)
    else:
        candidate = candidate.resolve(strict=False)

    if not candidate.exists() or candidate.suffix.lower() != ".zip":
        raise FileNotFoundError(f"Backup not found: {candidate}")
    if candidate != BACKUP_DIR and BACKUP_DIR not in candidate.parents:
        raise ValueError("Backup file must be inside 04_OUTPUT\\backups")

    snapshot = create_restore_snapshot()
    extracted, overwritten = _safe_extract_zip(candidate, ROOT)

    result = {
        "status": "ok",
        "restored_from": str(candidate),
        "snapshot_created": str(snapshot),
        "extracted_entries": extracted,
        "overwritten_files": overwritten,
    }
    _log("restore_completed", result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="VO3LK3R Restore Engine")
    parser.add_argument("--list", action="store_true", help="List available backups")
    parser.add_argument("--backup", default="", help="Backup zip name or full path")
    parser.add_argument("--confirm", action="store_true", help="Confirm restore execution")
    args = parser.parse_args()

    if args.list:
        payload = list_backups_metadata()
        print(json.dumps(payload, ensure_ascii=True, indent=2))
        return 0

    if not args.backup:
        print(json.dumps({"ok": False, "error": "missing --backup"}, ensure_ascii=True, indent=2))
        return 1

    result = restore_backup(backup_file=args.backup, confirm=bool(args.confirm))
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
