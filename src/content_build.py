import argparse
import csv
import hashlib
import json
import logging
from datetime import datetime
from pathlib import Path

from src.tracing import setup_tracing, trace_operation

logger = logging.getLogger(__name__)


def _now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(8192):
            h.update(chunk)
    return h.hexdigest()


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
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _write_manifest(artifact: Path) -> None:
    sha = _sha256_file(artifact)
    (artifact.parent / f"{artifact.name}.sha256").write_text(sha, encoding="utf-8")
    manifest = {
        "artifact": artifact.name,
        "sha256": sha,
        "generated_at": _now_iso(),
    }
    (artifact.parent / f"{artifact.name}.manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def _write_artifacts(row: dict, out_dir: Path) -> Path:
    out_bundle = out_dir / "content" / row["id"]
    out_bundle.mkdir(parents=True, exist_ok=True)

    title = row.get("title") or f"Content {row.get('id')}"
    hook = row.get("hook") or ""
    beats = row.get("beats") or ""
    cta = row.get("cta") or ""
    hashtags = row.get("hashtags") or ""
    length_s = row.get("length_s") or ""
    platform = row.get("platform") or ""
    fmt = row.get("format") or ""

    prompt_md = out_bundle / "prompt.md"
    script_md = out_bundle / "script.md"
    metadata_json = out_bundle / "metadata.json"

    prompt_md.write_text(
        "\n".join(
            [
                f"# {title}",
                "",
                f"Hook: {hook}",
                f"Beats: {beats}",
                f"CTA: {cta}",
                f"Hashtags: {hashtags}",
                f"Length (s): {length_s}",
                f"Platform: {platform}",
                f"Format: {fmt}",
                "",
                "Write the final script following the beats above.",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    script_md.write_text(
        "\n".join(
            [
                f"# Script: {title}",
                "",
                hook,
                "",
                beats,
                "",
                cta,
                "",
                hashtags,
            ]
        ).strip()
        + "\n",
        encoding="utf-8",
    )

    artifact_path = f"output/content/{row.get('id')}/"
    metadata = {
        "id": row.get("id"),
        "title": title,
        "platform": platform,
        "format": fmt,
        "status": "ready",
        "generated_at": _now_iso(),
        "artifact_path": artifact_path,
    }
    metadata_json.write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    for art in (prompt_md, script_md, metadata_json):
        _write_manifest(art)

    return out_bundle


def _select_rows(rows: list[dict], *, target_id: str | None, next_only: bool, limit: int | None) -> list[dict]:
    if target_id:
        return [r for r in rows if (r.get("id") or "").strip() == target_id]

    new_rows = [r for r in rows if (r.get("status") or "").strip().lower() == "new"]
    if next_only and not limit:
        limit = 1
    return new_rows[:limit] if limit else new_rows


def main() -> None:
    setup_tracing(service_name="content-build")
    with trace_operation("content_build.main"):
        parser = argparse.ArgumentParser(description="Build content artifacts from content_queue")
        parser.add_argument("--ssot-root", required=True)
        parser.add_argument("--id")
        parser.add_argument("--next", action="store_true")
        parser.add_argument("--limit", type=int)
        parser.add_argument("--out", default="output")
        parser.add_argument("--rebuild", action="store_true")
        args = parser.parse_args()

        ssot_root = Path(args.ssot_root)
        out_dir = Path(args.out)
        rows, csv_path = _load_queue(ssot_root)
        selected = _select_rows(rows, target_id=args.id, next_only=args.next, limit=args.limit)

        built = 0
        skipped = 0
        for row in selected:
            status = (row.get("status") or "").strip().lower()
            if status == "ready" and not args.rebuild:
                logger.info(f"[SKIP] already ready: {row.get('id')}")
                skipped += 1
                continue

            bundle = _write_artifacts(row, out_dir)
            row["status"] = "ready"
            row["artifact_path"] = f"output/content/{row.get('id')}/"
            row["updated_at"] = _now_iso()
            logger.info(f"[OK] content built: {row.get('id')} -> {bundle}")
            built += 1

        if built > 0:
            _save_queue(rows, csv_path)
        elif skipped == 0:
            logger.info("[SKIP] no matching rows")

        # Update Shared State
        try:
            from src.shared_state import SharedStateManager

            state_path = out_dir / "shared_state.json"
            state = SharedStateManager()
            if state_path.exists():
                state.load_from_file(state_path)

            state.set_sync("content.built_count", built, agent_name="content_agent")
            state.set_sync("content.skipped_count", skipped, agent_name="content_agent")
            state.set_sync("content.status", "success", agent_name="content_agent")
            state.set_sync("content.timestamp", _now_iso(), agent_name="content_agent")

            state.save_to_file(state_path)
        except Exception as e:
            logger.warning(f"Failed to update shared state: {e}")


if __name__ == "__main__":
    main()
