from __future__ import annotations

import argparse
import json
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _collect_manifests(dist_root: Path, window: int) -> list[dict]:
    paths = list(dist_root.glob("*/run_manifest.json"))
    paths.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    out = []
    for p in paths[: max(1, window)]:
        try:
            out.append(json.loads(p.read_text(encoding="utf-8")))
        except Exception:
            continue
    return out


def _build(manifests: list[dict], min_contrast: float) -> dict:
    rows = []
    fails = 0
    for m in manifests:
        qa = m.get("checks", {}).get("qa_metrics", {}).get("thumbnail", {})
        contrast = float(qa.get("contrast", 0.0))
        focus = bool(qa.get("focus_words_ok", False))
        ok = contrast >= min_contrast and focus
        if not ok:
            fails += 1
        rows.append(
            {"run_id": m.get("run_id"), "contrast": round(contrast, 3), "focus_words_ok": focus, "legibility_ok": ok}
        )
    score = round(max(0.0, 100.0 - (fails / max(1, len(rows))) * 100.0), 2)
    actions = (
        ["increase_text_contrast_and_stroke", "limit_thumbnail_to_3_to_6_focus_words"]
        if fails > 0
        else ["legibility_stable_keep_current_template"]
    )
    return {"runs": len(rows), "fails": fails, "legibility_score": score, "actions": actions, "rows": rows[:30]}


def _write_md(path: Path, payload: dict) -> None:
    lines = [
        "# Thumbnail Legibility Audit",
        "",
        f"- runs: {payload.get('runs', 0)}",
        f"- fails: {payload.get('fails', 0)}",
        f"- legibility_score: {payload.get('legibility_score', 0)}/100",
        "",
        "## Actions",
    ]
    for action in payload.get("actions", []):
        lines.append(f"- {action}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit thumbnail legibility from QA metrics.")
    parser.add_argument("--window", type=int, default=40)
    parser.add_argument("--min-contrast", type=float, default=0.2)
    parser.add_argument("--json-out", default="output/autopilot/thumbnail_legibility_audit.json")
    parser.add_argument("--md-out", default="output/autopilot/thumbnail_legibility_audit.md")
    args = parser.parse_args()
    root = _repo_root()
    payload = _build(_collect_manifests(root / "dist", args.window), args.min_contrast)
    jp = root / args.json_out
    mp = root / args.md_out
    jp.parent.mkdir(parents=True, exist_ok=True)
    jp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(mp, payload)
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
