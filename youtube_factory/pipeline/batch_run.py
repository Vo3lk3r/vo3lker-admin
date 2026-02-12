from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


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


def main() -> int:
    parser = argparse.ArgumentParser(description="Batch run YouTube factory pipeline")
    parser.add_argument("--topics", type=str, default="input/topics.txt", help="Text file with one topic per line")
    parser.add_argument("--style", type=str, default="tech_authority", help="Style preset")
    parser.add_argument("--tts-provider", type=str, default="auto", help="TTS provider")
    parser.add_argument("--limit", type=int, default=5, help="Max topics to process")
    args = parser.parse_args()

    root = _repo_root()
    topics = _load_topics(root / args.topics)[: max(1, args.limit)]
    if not topics:
        print("No topics found for batch run.")
        return 1

    out: list[dict[str, str | int]] = []
    for idx, topic in enumerate(topics, start=1):
        topic_file = root / "input" / f"topic_batch_{idx:03d}.md"
        topic_file.parent.mkdir(parents=True, exist_ok=True)
        topic_file.write_text(topic, encoding="utf-8")
        cmd = [
            sys.executable,
            "-m",
            "youtube_factory.pipeline.run",
            "--topic",
            str(topic_file.relative_to(root)),
            "--style",
            args.style,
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
