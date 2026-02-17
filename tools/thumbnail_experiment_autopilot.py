from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def run_for_topic(topic_file: Path, style: str, transcript_provider: str) -> dict[str, object]:
    cmd = [
        sys.executable,
        "-m",
        "youtube_factory.pipeline.run",
        "--topic",
        str(topic_file.as_posix()),
        "--style",
        style,
        "--tts-provider",
        "offline_synth",
        "--transcript-provider",
        transcript_provider,
        "--no-music",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    run_id = ""
    for line in proc.stdout.splitlines():
        if line.startswith("run_id="):
            run_id = line.split("=", 1)[1].strip()
    return {"topic": topic_file.name, "exit_code": proc.returncode, "run_id": run_id}


def main() -> int:
    parser = argparse.ArgumentParser(description="Run thumbnail experiments across topics")
    parser.add_argument("--topics", type=str, default="input/topics.txt")
    parser.add_argument("--style", type=str, default="tech_authority")
    parser.add_argument(
        "--transcript-provider",
        type=str,
        default="whisper",
        choices=["auto", "whisper", "vosk", "none"],
    )
    parser.add_argument("--limit", type=int, default=3)
    parser.add_argument("--out", type=str, default="output/autopilot/thumbnail_experiment.json")
    args = parser.parse_args()

    root = _repo_root()
    topics_file = root / args.topics
    lines = [line.strip() for line in topics_file.read_text(encoding="utf-8").splitlines() if line.strip()]
    temp_topics: list[Path] = []
    results: list[dict[str, object]] = []
    for i, topic in enumerate(lines[: max(1, args.limit)], start=1):
        tf = root / "input" / f"thumb_topic_{i:03d}.md"
        tf.write_text(topic, encoding="utf-8")
        temp_topics.append(tf)
        results.append(run_for_topic(tf.relative_to(root), args.style, args.transcript_provider))

    leaderboard = []
    for result in results:
        if int(result["exit_code"]) != 0 or not result["run_id"]:
            continue
        manifest = root / "dist" / str(result["run_id"]) / "run_manifest.json"
        if not manifest.exists():
            continue
        data = json.loads(manifest.read_text(encoding="utf-8"))
        selection = data.get("checks", {}).get("thumbnail_selection", {})
        best = max(selection.get("candidates", []), key=lambda c: float(c.get("score", 0.0)), default={})
        leaderboard.append(
            {
                "run_id": result["run_id"],
                "topic": result["topic"],
                "selected_variant": selection.get("selected_variant"),
                "best_score": best.get("score", 0.0),
            }
        )

    out = {"results": results, "leaderboard": sorted(leaderboard, key=lambda x: x["best_score"], reverse=True)}
    out_path = root / args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    for tf in temp_topics:
        tf.unlink(missing_ok=True)
    print(f"thumbnail_experiment={out_path}")
    return 0 if all(int(r["exit_code"]) == 0 for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
