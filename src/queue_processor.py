import argparse
import csv
import json
import hashlib
import logging
from pathlib import Path
from datetime import datetime

logger = logging.getLogger(__name__)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(8192):
            h.update(chunk)
    return h.hexdigest()


def _now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _load_queue(ssot_root: Path) -> tuple[list[dict], Path]:
    csv_path = ssot_root / "registers" / "content_queue.csv"
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    return rows, csv_path


def _save_queue(rows: list[dict], csv_path: Path) -> None:
    if not rows:
        return
    fieldnames = rows[0].keys()
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def _write_artifacts(row: dict, out_root: Path) -> None:
    out_dir = out_root / "content" / row["id"]
    out_dir.mkdir(parents=True, exist_ok=True)

    script_txt = out_dir / "script.txt"
    meta_json = out_dir / "meta.json"

    title = row.get("title") or "Content Item"
    platform = row.get("platform") or "tiktok"
    fmt = row.get("format") or "short"
    body = f"{title}\nPlatform: {platform}\nFormat: {fmt}\n"
    script_txt.write_text(body, encoding="utf-8")

    meta = {
        "id": row.get("id"),
        "title": title,
        "platform": platform,
        "format": fmt,
        "status": "built",
        "generated_at": _now_iso(),
        "artifact_path": f"output/content/{row.get('id')}/",
    }
    meta_json.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    for art in [script_txt, meta_json]:
        sha = _sha256_file(art)
        (art.parent / f"{art.name}.sha256").write_text(sha, encoding="utf-8")
        manifest = {
            "artifact": art.name,
            "sha256": sha,
            "generated_at": _now_iso(),
        }
        (art.parent / f"{art.name}.manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")


def process_queue(*, ssot_root: Path, out_dir: Path, limit: int | None = None, rebuild: bool = False) -> dict:
    rows, csv_path = _load_queue(ssot_root)
    new_rows = [r for r in rows if (r.get("status") or "").strip().lower() == "new"]
    selected = new_rows[:limit] if limit else new_rows

    built = 0
    for row in selected:
        if (row.get("status") or "").strip().lower() == "built" and not rebuild:
            continue
        _write_artifacts(row, out_dir)
        row["status"] = "built"
        row["artifact_path"] = f"output/content/{row['id']}/"
        row["updated_at"] = _now_iso()
        built += 1

    if built > 0:
        _save_queue(rows, csv_path)

    return {"selected": len(selected), "built": built, "csv_path": str(csv_path)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Process content_queue into built artifacts")
    parser.add_argument("--ssot-root", required=True)
    parser.add_argument("--out", default="output")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--rebuild", action="store_true")
    args = parser.parse_args()

    ssot_root = Path(args.ssot_root)
    out_dir = Path(args.out)
    res = process_queue(ssot_root=ssot_root, out_dir=out_dir, limit=args.limit, rebuild=args.rebuild)
    logger.info(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()
