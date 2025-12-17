from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from src.evidence import sha256_file, write_manifest_for_primary


def _now_iso_seconds() -> str:
    return datetime.now().replace(microsecond=0).isoformat()


def _priority_rank(value: str) -> int:
    s = str(value or "").strip().upper()
    if s.startswith("P") and s[1:].isdigit():
        return int(s[1:])
    return 99


def _parse_date_yyyy_mm_dd(value: str) -> tuple[int, int, int] | None:
    s = str(value or "").strip()
    if not s:
        return None
    try:
        dt = datetime.strptime(s, "%Y-%m-%d")
        return (dt.year, dt.month, dt.day)
    except Exception:
        return None


def _parse_iso_datetime(value: str) -> datetime | None:
    s = str(value or "").strip()
    if not s:
        return None
    try:
        return datetime.fromisoformat(s)
    except Exception:
        return None


def _ensure_optional_columns(csv_path: Path, *, optional_cols: list[str]) -> bool:
    """Ensure optional columns exist in the CSV header.

    Returns True if the file was rewritten.
    """

    csv_path = csv_path.resolve()
    if not csv_path.exists():
        raise FileNotFoundError(f"content queue registry not found: {csv_path}")

    with csv_path.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        header = list(reader.fieldnames or [])
        rows = list(reader)

    missing = [c for c in optional_cols if c not in header]
    if not missing:
        return False

    new_header = list(header) + missing

    tmp = csv_path.with_suffix(csv_path.suffix + ".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=new_header)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: (r.get(k) or "") for k in new_header})

    tmp.replace(csv_path)
    return True


def _load_queue_rows(csv_path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with csv_path.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        header = list(reader.fieldnames or [])
        rows = [{k: (v if v is not None else "") for k, v in r.items()} for r in reader]
    return header, rows


def _write_queue_rows(csv_path: Path, header: list[str], rows: list[dict[str, str]]) -> None:
    tmp = csv_path.with_suffix(csv_path.suffix + ".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=header)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: (r.get(k) or "") for k in header})
    tmp.replace(csv_path)


def _is_active_status(status: str) -> bool:
    s = str(status or "").strip().lower()
    return s not in {"published", "closed"}


def _sort_key(row: dict[str, str]) -> tuple:
    pr = _priority_rank(row.get("priority") or "")

    due_tuple = _parse_date_yyyy_mm_dd(row.get("due") or "")
    if due_tuple is None:
        due_tuple = (9999, 12, 31)

    created = _parse_iso_datetime(row.get("created_at") or "")
    if created is None:
        created = datetime.max

    rid = str(row.get("id") or "")
    return (pr, due_tuple, created, rid)


@dataclass(frozen=True)
class ProcessContentQueueResult:
    selected_ids: list[str]
    batch_index: Path
    batch_manifest_json: Path
    batch_manifest_sha256: Path
    before_queue_sha256: str | None
    after_queue_sha256: str | None


def process_content_queue(*, ssot_root: Path, out_dir: Path, limit: int = 10, advance: bool = False) -> ProcessContentQueueResult:
    """Process the SSOT content queue.

    Expected layout:
    - <ssot_root>/registers/content_queue.csv

    Behavior (as required by tests):
    - Deterministic ordering by priority, due, created_at
    - Skips rows with status in {published, closed}
    - Writes briefs to <out_dir>/content/<id>/brief.md
    - Writes batch index to <out_dir>/content/BATCH_INDEX.md + manifest pair
    - Migration: ensures optional columns script_path + publish_url exist
    - If advance=True:
      - draft -> ready when script_path exists
      - ready -> published when publish_url non-empty
      - returns before/after sha256 for the queue CSV
    """

    ssot_root = Path(ssot_root).resolve()
    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    queue_csv = (ssot_root / "registers" / "content_queue.csv").resolve()

    _ensure_optional_columns(queue_csv, optional_cols=["script_path", "publish_url"])

    header, rows = _load_queue_rows(queue_csv)

    active = [r for r in rows if _is_active_status(r.get("status") or "")]
    active_sorted = sorted(active, key=_sort_key)

    if limit is None or int(limit) <= 0:
        selected = active_sorted
    else:
        selected = active_sorted[: int(limit)]

    selected_ids = [str(r.get("id") or "").strip() for r in selected if str(r.get("id") or "").strip()]

    content_root = (out_dir / "content").resolve()
    content_root.mkdir(parents=True, exist_ok=True)

    briefs: list[Path] = []
    for r in selected:
        cid = str(r.get("id") or "").strip()
        if not cid:
            continue
        item_dir = (content_root / cid).resolve()
        item_dir.mkdir(parents=True, exist_ok=True)
        brief_path = (item_dir / "brief.md").resolve()

        lines = [
            f"# Content Brief: {cid}",
            "",
            f"title: {str(r.get('title') or '').strip()}",
            f"platform: {str(r.get('platform') or '').strip()}",
            f"format: {str(r.get('format') or '').strip()}",
            f"length: {str(r.get('length') or '').strip()}",
            f"priority: {str(r.get('priority') or '').strip()}",
            f"due: {str(r.get('due') or '').strip()}",
            f"status: {str(r.get('status') or '').strip()}",
            f"created_at: {str(r.get('created_at') or '').strip()}",
            f"source: {str(r.get('source') or '').strip()}",
        ]

        sp = str(r.get("script_path") or "").strip()
        if sp:
            lines.append(f"script_path: {sp}")
        pu = str(r.get("publish_url") or "").strip()
        if pu:
            lines.append(f"publish_url: {pu}")

        brief_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        briefs.append(brief_path)

    batch_index = (content_root / "BATCH_INDEX.md").resolve()
    index_lines = [
        "# Content Batch Index",
        "",
        f"generated_at: {_now_iso_seconds()}",
        "",
        "selected_ids:",
    ]
    for cid in selected_ids:
        index_lines.append(f"- {cid}")

    batch_index.write_text("\n".join(index_lines) + "\n", encoding="utf-8")

    manifest_json, manifest_sha = write_manifest_for_primary(
        primary_path=batch_index,
        artifacts=[batch_index, *sorted(briefs, key=lambda p: str(p))],
        context={
            "queue_processor": {
                "ssot_root": str(ssot_root),
                "queue_csv": str(queue_csv),
                "out_dir": str(out_dir),
                "limit": int(limit),
                "advance": bool(advance),
            }
        },
    )

    before_sha: str | None = None
    after_sha: str | None = None

    if advance:
        before_sha = sha256_file(queue_csv)

        changed = False
        now_iso = _now_iso_seconds()
        for r in rows:
            status = str(r.get("status") or "").strip().lower()
            if status == "draft":
                sp = str(r.get("script_path") or "").strip()
                if sp and Path(sp).exists():
                    r["status"] = "ready"
                    if "updated_at" in header:
                        r["updated_at"] = now_iso
                    changed = True
            elif status == "ready":
                pu = str(r.get("publish_url") or "").strip()
                if pu:
                    r["status"] = "published"
                    if "updated_at" in header:
                        r["updated_at"] = now_iso
                    changed = True

        if changed:
            _write_queue_rows(queue_csv, header, rows)

        after_sha = sha256_file(queue_csv)

    return ProcessContentQueueResult(
        selected_ids=selected_ids,
        batch_index=batch_index,
        batch_manifest_json=manifest_json,
        batch_manifest_sha256=manifest_sha,
        before_queue_sha256=before_sha,
        after_queue_sha256=after_sha,
    )


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="queue_processor", description="Process SSOT content queues (offline)")
    p.add_argument("--ssot-root", required=True, help="Path to SSOT root")
    p.add_argument("--out", required=True, help="Output directory for batch artifacts")
    p.add_argument("--limit", type=int, default=10, help="Max items to select (<=0 means all)")
    p.add_argument("--advance", action="store_true", help="Advance statuses when criteria met")
    return p


def main() -> int:
    args = build_parser().parse_args()
    res = process_content_queue(
        ssot_root=Path(args.ssot_root),
        out_dir=Path(args.out),
        limit=int(args.limit),
        advance=bool(args.advance),
    )
    print("Selected IDs:", ", ".join(res.selected_ids))
    print("Batch index:", res.batch_index)
    print("Manifest json:", res.batch_manifest_json)
    print("Manifest sha256:", res.batch_manifest_sha256)
    if res.before_queue_sha256 and res.after_queue_sha256:
        print("Queue sha256 before:", res.before_queue_sha256)
        print("Queue sha256 after :", res.after_queue_sha256)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

