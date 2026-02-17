from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

REQUIRED_SECTIONS = [
    "1) Kurzfassung (DE)",
    "2) Script Package",
    "3) Voice Package",
    "4) Visual Plan",
    "5) Editing + Audio Mastering Recipe",
    "6) QC / DoD + Fix Plan Triggers",
    "7) YouTube Packaging",
    "8) Next action options",
]


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _collect_run_dirs(dist_root: Path, window: int) -> list[Path]:
    dirs = [p for p in dist_root.iterdir() if p.is_dir() and not p.name.startswith("_")] if dist_root.exists() else []
    dirs.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return dirs[: max(1, window)]


def _normalize_lines(path: Path) -> list[str]:
    if not path.exists():
        return []
    return [line.strip() for line in path.read_text(encoding="utf-8", errors="ignore").splitlines() if line.strip()]


def _check_governor_output(path: Path) -> dict[str, object]:
    lines = _normalize_lines(path)
    found = [section for section in REQUIRED_SECTIONS if section in lines]
    missing = [section for section in REQUIRED_SECTIONS if section not in found]
    return {
        "exists": path.exists(),
        "found_sections": found,
        "missing_sections": missing,
        "section_count": len(found),
        "ok": len(missing) == 0,
    }


def _build(run_dirs: list[Path], min_ready_rate: float) -> dict[str, object]:
    details: list[dict[str, object]] = []
    ok_count = 0
    for run_dir in run_dirs:
        result = _check_governor_output(run_dir / "governor_output.md")
        ok_count += 1 if bool(result["ok"]) else 0
        details.append(
            {
                "run_id": run_dir.name,
                "governor_output_exists": bool(result["exists"]),
                "sections_ok": bool(result["ok"]),
                "section_count": int(result["section_count"]),
                "missing_sections": list(result["missing_sections"]),
            }
        )
    runs_checked = len(details)
    ready_rate = round(ok_count / max(1, runs_checked), 3)
    decision = "pass" if ready_rate >= float(min_ready_rate) else "block"
    actions = ["ensure_governor_output_md_in_each_run", "enforce_8_section_contract_before_publish"]
    if decision == "block":
        actions.insert(0, "hold_publish_until_governor_output_is_complete")
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "runs_checked": runs_checked,
        "runs_ok": ok_count,
        "ready_rate": ready_rate,
        "min_ready_rate": float(min_ready_rate),
        "decision": decision,
        "required_sections": REQUIRED_SECTIONS,
        "actions": actions,
        "details": details,
    }


def _write_md(path: Path, payload: dict[str, object]) -> None:
    lines = [
        "# Governor Output Gate",
        "",
        f"- runs_checked: {payload.get('runs_checked', 0)}",
        f"- runs_ok: {payload.get('runs_ok', 0)}",
        f"- ready_rate: {payload.get('ready_rate', 0)}",
        f"- min_ready_rate: {payload.get('min_ready_rate', 1.0)}",
        f"- decision: {payload.get('decision', 'unknown')}",
        "",
        "## Actions",
    ]
    for action in payload.get("actions", []):
        lines.append(f"- {action}")
    lines.extend(["", "## Details"])
    for item in payload.get("details", []):
        missing = item.get("missing_sections", [])
        lines.append(
            f"- {item.get('run_id')}: exists={item.get('governor_output_exists')} sections_ok={item.get('sections_ok')} missing={missing}"
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Gate for deterministic 8-section governor_output.md contract.")
    parser.add_argument("--window", type=int, default=20, help="Number of latest dist runs to check.")
    parser.add_argument("--min-ready-rate", type=float, default=1.0, help="Minimum required pass rate (0..1).")
    parser.add_argument("--json-out", default="output/autopilot/governor_output_gate.json")
    parser.add_argument("--md-out", default="output/autopilot/governor_output_gate.md")
    parser.add_argument(
        "--fail-on-block",
        action="store_true",
        default=True,
        help="Return exit code 1 when decision=block.",
    )
    args = parser.parse_args()

    root = _repo_root()
    run_dirs = _collect_run_dirs(root / "dist", args.window)
    payload = _build(run_dirs, args.min_ready_rate)
    json_path = root / args.json_out
    md_path = root / args.md_out
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(md_path, payload)
    print(json.dumps(payload, ensure_ascii=False))
    if args.fail_on_block and str(payload.get("decision", "")).strip().lower() == "block":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
