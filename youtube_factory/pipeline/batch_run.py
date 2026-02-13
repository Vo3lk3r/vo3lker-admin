from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

from youtube_factory.styles import STYLE_PROFILES


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _load_topics(path: Path) -> list[str]:
    if not path.exists():
        return []
    lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return lines


def _extract_kv(stdout: str, key: str) -> str:
    match = re.search(rf"(?m)^{re.escape(key)}=(.+)$", stdout)
    return match.group(1).strip() if match else ""


def _select_style(topic: str, style_arg: str, index: int, core_style: str = "tech_authority") -> str:
    if style_arg != "auto":
        return style_arg
    # 70/20/10 allocation with deterministic topic hash.
    # 70% core style, 20% growth style, 10% explore styles.
    digest = hashlib.sha1(f"{topic}:{index}".encode()).hexdigest()
    slot = int(digest[:2], 16) % 10
    if slot < 7:
        return core_style
    if slot < 9:
        return "mystery_shock" if core_style != "mystery_shock" else "tech_authority"
    return "urban_impact" if int(digest[-1], 16) % 2 == 0 else "spiritual_deep"


def _resolve_core_style(root: Path) -> str:
    winner_path = root / "output" / "autopilot" / "revenue_winner_pick.json"
    if winner_path.exists():
        try:
            payload = json.loads(winner_path.read_text(encoding="utf-8"))
            winners = payload.get("winners", []) if isinstance(payload, dict) else []
            if winners:
                candidate = str(winners[0].get("style", "")).strip()
                if candidate in STYLE_PROFILES:
                    return candidate
        except Exception:
            pass
    cohort_path = root / "output" / "autopilot" / "cohort_report.json"
    if not cohort_path.exists():
        return "tech_authority"
    try:
        payload = json.loads(cohort_path.read_text(encoding="utf-8"))
        candidate = str(payload.get("best_style", "")).strip()
        if candidate in STYLE_PROFILES:
            return candidate
    except Exception:
        pass
    return "tech_authority"


def main() -> int:
    parser = argparse.ArgumentParser(description="Batch run YouTube factory pipeline")
    parser.add_argument("--topics", type=str, default="input/topics.txt", help="Text file with one topic per line")
    parser.add_argument("--style", type=str, default="auto", help="Style preset or 'auto' (70/20/10 allocator)")
    parser.add_argument("--tts-provider", type=str, default="auto", help="TTS provider")
    parser.add_argument("--limit", type=int, default=5, help="Max topics to process")
    args = parser.parse_args()

    root = _repo_root()
    core_style = _resolve_core_style(root)
    topics = _load_topics(root / args.topics)[: max(1, args.limit)]
    if not topics:
        print("No topics found for batch run.")
        return 1

    out: list[dict[str, str | int]] = []
    for idx, topic in enumerate(topics, start=1):
        topic_file = root / "input" / f"topic_batch_{idx:03d}.md"
        topic_file.parent.mkdir(parents=True, exist_ok=True)
        topic_file.write_text(topic, encoding="utf-8")
        selected_style = _select_style(topic=topic, style_arg=args.style, index=idx, core_style=core_style)
        if selected_style not in STYLE_PROFILES:
            print(f"Unsupported style: {selected_style}")
            return 1
        cmd = [
            sys.executable,
            "-m",
            "youtube_factory.pipeline.run",
            "--topic",
            str(topic_file.relative_to(root)),
            "--style",
            selected_style,
            "--tts-provider",
            args.tts_provider,
        ]
        proc = subprocess.run(cmd, cwd=str(root), capture_output=True, text=True)
        raw_stdout = proc.stdout.strip()
        out.append(
            {
                "index": idx,
                "topic": topic,
                "exit_code": proc.returncode,
                "stdout": raw_stdout,
                "run_id": _extract_kv(raw_stdout, "run_id"),
                "dist": _extract_kv(raw_stdout, "dist"),
                "qa": _extract_kv(raw_stdout, "qa"),
                "style": selected_style,
            }
        )
        if proc.returncode != 0:
            print(proc.stdout)
            print(proc.stderr)
            break
    result_path = root / "youtube_factory" / "runs" / "batch_last.json"
    result_path.parent.mkdir(parents=True, exist_ok=True)
    result_path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"batch_results={result_path}")
    return 0 if all(int(item["exit_code"]) == 0 for item in out) else 1


if __name__ == "__main__":
    raise SystemExit(main())
