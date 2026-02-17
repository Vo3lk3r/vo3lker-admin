from __future__ import annotations

import argparse
import json
from pathlib import Path

RISK_PATTERNS = [
    "garantiert",
    "100%",
    "ohne risiko",
    "sicher reich",
    "heilung",
    "finanzielle garantie",
]


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _collect_scripts(dist_root: Path, window: int) -> list[tuple[str, Path]]:
    runs = sorted([p for p in dist_root.glob("*") if p.is_dir()], key=lambda p: p.stat().st_mtime, reverse=True)
    out: list[tuple[str, Path]] = []
    for run in runs[: max(1, window)]:
        script = run / "script.txt"
        if script.exists():
            out.append((run.name, script))
    return out


def _build(rows: list[tuple[str, Path]]) -> dict:
    items = []
    flagged = 0
    for run_id, path in rows:
        text = path.read_text(encoding="utf-8", errors="ignore").lower()
        hits = [p for p in RISK_PATTERNS if p in text]
        is_flagged = len(hits) > 0
        if is_flagged:
            flagged += 1
        items.append({"run_id": run_id, "flagged": is_flagged, "hits": hits})
    return {
        "runs_scanned": len(items),
        "flagged_runs": flagged,
        "risk_rate": round(flagged / max(1, len(items)), 3),
        "actions": ["soften_absolute_claims", "add_context_and_disclaimer_for_sensitive_claims"],
        "rows": items[:50],
    }


def _write_md(path: Path, payload: dict) -> None:
    lines = [
        "# Script Compliance Filter",
        "",
        f"- runs_scanned: {payload.get('runs_scanned', 0)}",
        f"- flagged_runs: {payload.get('flagged_runs', 0)}",
        f"- risk_rate: {payload.get('risk_rate', 0)}",
        "",
        "## Actions",
    ]
    for action in payload.get("actions", []):
        lines.append(f"- {action}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan generated scripts for high-risk claim patterns.")
    parser.add_argument("--window", type=int, default=50)
    parser.add_argument("--json-out", default="output/autopilot/script_compliance_filter.json")
    parser.add_argument("--md-out", default="output/autopilot/script_compliance_filter.md")
    args = parser.parse_args()
    root = _repo_root()
    payload = _build(_collect_scripts(root / "dist", args.window))
    jp = root / args.json_out
    mp = root / args.md_out
    jp.parent.mkdir(parents=True, exist_ok=True)
    jp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(mp, payload)
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
