from __future__ import annotations

import argparse
import json
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _collect_manifests(dist_root: Path, window: int) -> list[dict]:
    paths = list(dist_root.glob("*/run_manifest.json"))
    paths += list((dist_root / "_quarantine").glob("*/run_manifest.json"))
    paths.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    out: list[dict] = []
    for path in paths[: max(1, window)]:
        try:
            out.append(json.loads(path.read_text(encoding="utf-8")))
        except Exception:
            continue
    return out


def _build(manifests: list[dict]) -> dict:
    total = len(manifests)
    missing_links = 0
    missing_chapters = 0
    missing_hashtags = 0
    runs: list[dict] = []
    for m in manifests:
        run_id = str(m.get("run_id", ""))
        upload = m.get("outputs", {}).get("upload_kit", {})
        has_links = isinstance(upload, dict) and bool(upload.get("links"))
        has_chapters = isinstance(upload, dict) and bool(upload.get("chapters"))
        has_hashtags = isinstance(upload, dict) and bool(upload.get("hashtags"))
        if not has_links:
            missing_links += 1
        if not has_chapters:
            missing_chapters += 1
        if not has_hashtags:
            missing_hashtags += 1
        runs.append(
            {
                "run_id": run_id,
                "has_links": has_links,
                "has_chapters": has_chapters,
                "has_hashtags": has_hashtags,
            }
        )
    leak_score = round(
        min(100.0, ((missing_links * 2 + missing_chapters + missing_hashtags) / max(1, total * 4)) * 100), 2
    )
    actions: list[str] = []
    if missing_links > 0:
        actions.append("enforce_conversion_links_in_all_upload_kits")
    if missing_chapters > 0:
        actions.append("require_chapters_for_retention_and_seo")
    if missing_hashtags > 0:
        actions.append("ensure_hashtags_file_for_discoverability")
    if not actions:
        actions.append("no_leak_detected_keep_current_packaging_policy")
    return {
        "runs": total,
        "missing_links": missing_links,
        "missing_chapters": missing_chapters,
        "missing_hashtags": missing_hashtags,
        "revenue_leak_score": leak_score,
        "actions": actions,
        "rows": runs[:20],
    }


def _write_md(path: Path, payload: dict) -> None:
    lines = [
        "# Revenue Leak Scan",
        "",
        f"- runs: {payload['runs']}",
        f"- missing_links: {payload['missing_links']}",
        f"- missing_chapters: {payload['missing_chapters']}",
        f"- missing_hashtags: {payload['missing_hashtags']}",
        f"- revenue_leak_score: {payload['revenue_leak_score']}/100",
        "",
        "## Actions",
    ]
    for action in payload.get("actions", []):
        lines.append(f"- {action}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Detect packaging-based revenue leaks in recent runs.")
    parser.add_argument("--window", type=int, default=30)
    parser.add_argument("--json-out", default="output/autopilot/revenue_leak_scan.json")
    parser.add_argument("--md-out", default="output/autopilot/revenue_leak_scan.md")
    args = parser.parse_args()
    root = _repo_root()
    payload = _build(_collect_manifests(root / "dist", args.window))
    j = root / args.json_out
    m = root / args.md_out
    j.parent.mkdir(parents=True, exist_ok=True)
    j.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(m, payload)
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
