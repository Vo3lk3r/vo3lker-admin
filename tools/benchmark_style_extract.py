from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


ROOT = _repo_root()
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from youtube_factory.benchmark.extractor import (  # noqa: E402
    apply_manual_titles,
    build_style_overrides,
    parse_channel_benchmarks,
)


def _write_report(path: Path, benchmarks: list[object], overrides: dict, manual_titles_path: Path) -> None:
    lines = [
        "# Benchmark Extract Report",
        "",
        f"- channels: {len(benchmarks)}",
        f"- styles: {len(overrides)}",
        "",
        "## Channels",
    ]
    for item in benchmarks:
        lines.append(
            f"- {item.name} -> `{item.style}` ({len(item.video_urls)} videos, title_samples={len(item.title_samples)})"
        )
    lines.extend(["", "## Style Signals"])
    for style, payload in overrides.items():
        b = payload.get("_benchmark", {})
        lines.append(
            f"- `{style}`: videos={b.get('video_count', 0)}, channels={', '.join(b.get('channels', []))}, "
            f"question_weight={b.get('question_weight', 0)}, number_weight={b.get('number_weight', 0)}"
        )
    lines.extend(
        [
            "",
            "## Notes",
            "- Source: docs/youtube_factory/CHANNEL_BENCHMARKS.md",
            "- This extraction is deterministic and offline-first.",
            f"- Manual title hints: {manual_titles_path}",
            "- Optional future enhancement: enrich with yt-dlp metadata when available.",
        ]
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract benchmark-driven style overrides")
    parser.add_argument(
        "--benchmarks",
        type=str,
        default="docs/youtube_factory/CHANNEL_BENCHMARKS.md",
        help="Markdown source with channels/videos",
    )
    parser.add_argument(
        "--out",
        type=str,
        default="youtube_factory/config/benchmark_style_overrides.json",
        help="Output style override JSON",
    )
    parser.add_argument(
        "--manual-titles",
        type=str,
        default="docs/youtube_factory/BENCHMARK_MANUAL_TITLES.json",
        help="Optional manual title hints grouped by channel",
    )
    parser.add_argument(
        "--report",
        type=str,
        default="docs/youtube_factory/BENCHMARK_EXTRACT_REPORT.md",
        help="Output markdown report",
    )
    args = parser.parse_args()

    root = ROOT
    src = root / args.benchmarks
    out = root / args.out
    report = root / args.report
    manual = root / args.manual_titles
    benches = parse_channel_benchmarks(src)
    if manual.exists():
        payload = json.loads(manual.read_text(encoding="utf-8"))
        if isinstance(payload, dict):
            benches = apply_manual_titles(benches, payload)
    overrides = build_style_overrides(benches)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(overrides, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_report(report, benches, overrides, manual)
    print(f"benchmarks={len(benches)}")
    print(f"overrides={out}")
    print(f"report={report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
