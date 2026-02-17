from __future__ import annotations

import argparse
import json
from collections import defaultdict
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


def _build(manifests: list[dict]) -> dict:
    by_preset: dict[str, dict[str, float]] = defaultdict(lambda: {"runs": 0.0, "qa": 0.0, "quality": 0.0})
    for m in manifests:
        preset = str(m.get("inputs", {}).get("preset", "unknown"))
        qa = bool(m.get("checks", {}).get("qa_passed", False))
        q = float(m.get("checks", {}).get("qa_metrics", {}).get("quality_score", 0.0))
        by_preset[preset]["runs"] += 1
        by_preset[preset]["qa"] += 1 if qa else 0
        by_preset[preset]["quality"] += q
    rows = []
    for preset, v in by_preset.items():
        runs = int(v["runs"])
        rows.append(
            {
                "preset": preset,
                "runs": runs,
                "qa_pass_rate": round(v["qa"] / max(1, runs), 3),
                "avg_quality": round(v["quality"] / max(1, runs), 2),
            }
        )
    rows.sort(key=lambda r: (r["avg_quality"], r["qa_pass_rate"]), reverse=True)
    best = rows[0]["preset"] if rows else "unknown"
    return {
        "personas": rows,
        "best_persona": best,
        "actions": [f"prefer_tts_preset:{best}", "test_second_best_persona_in_next_batch"],
    }


def _write_md(path: Path, payload: dict) -> None:
    lines = [
        "# Voice Persona Report",
        "",
        f"- best_persona: {payload.get('best_persona', 'unknown')}",
        "",
        "## Personas",
    ]
    for row in payload.get("personas", []):
        lines.append(f"- {row['preset']}: runs={row['runs']} qa={row['qa_pass_rate']} avg_quality={row['avg_quality']}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Measure TTS persona performance from run manifests.")
    parser.add_argument("--window", type=int, default=80)
    parser.add_argument("--json-out", default="output/autopilot/voice_persona_report.json")
    parser.add_argument("--md-out", default="output/autopilot/voice_persona_report.md")
    args = parser.parse_args()
    root = _repo_root()
    payload = _build(_collect_manifests(root / "dist", args.window))
    jp = root / args.json_out
    mp = root / args.md_out
    jp.parent.mkdir(parents=True, exist_ok=True)
    jp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(mp, payload)
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
