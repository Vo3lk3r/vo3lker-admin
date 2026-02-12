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
    apply_title_map,
    build_style_overrides,
    merge_title_maps,
    parse_channel_benchmarks,
)
from youtube_factory.benchmark.yt_ingest import fetch_video_titles  # noqa: E402


def _write_report(
    path: Path,
    benchmarks: list[object],
    overrides: dict,
    manual_titles_path: Path,
    yt_cache_path: Path,
    live_enrich: bool,
    yt_errors: list[str],
) -> None:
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
            f"- yt cache: {yt_cache_path}",
            f"- live enrich enabled: {live_enrich}",
            f"- yt ingest errors: {', '.join(yt_errors) if yt_errors else 'none'}",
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
    parser.add_argument(
        "--yt-cache",
        type=str,
        default="docs/youtube_factory/BENCHMARK_YTDLP_CACHE.json",
        help="Cache file for yt-dlp fetched titles",
    )
    parser.add_argument(
        "--enrich-live",
        action="store_true",
        help="Fetch live video titles via yt-dlp when available",
    )
    args = parser.parse_args()

    root = ROOT
    src = root / args.benchmarks
    out = root / args.out
    report = root / args.report
    manual = root / args.manual_titles
    yt_cache = root / args.yt_cache
    benches = parse_channel_benchmarks(src)
    manual_map: dict[str, list[str]] = {}
    if manual.exists():
        payload = json.loads(manual.read_text(encoding="utf-8"))
        if isinstance(payload, dict):
            manual_map = {str(k): [str(x) for x in v] for k, v in payload.items() if isinstance(v, list)}
            benches = apply_manual_titles(benches, manual_map)

    cache_map: dict[str, list[str]] = {}
    if yt_cache.exists():
        payload = json.loads(yt_cache.read_text(encoding="utf-8"))
        if isinstance(payload, dict):
            cache_map = {str(k): [str(x) for x in v] for k, v in payload.items() if isinstance(v, list)}
    yt_errors: list[str] = []
    live_map: dict[str, list[str]] = {}
    if args.enrich_live:
        for ch in benches:
            mapping, errors = fetch_video_titles(ch.video_urls)
            yt_errors.extend(errors)
            live_titles = [t for _, t in mapping.items() if str(t).strip()]
            if live_titles:
                live_map[ch.name] = live_titles
        if live_map:
            yt_cache.parent.mkdir(parents=True, exist_ok=True)
            yt_cache.write_text(json.dumps(live_map, indent=2, ensure_ascii=False), encoding="utf-8")

    merged = merge_title_maps(manual_map, cache_map, live_map)
    if merged:
        benches = apply_title_map(benches, merged)
    overrides = build_style_overrides(benches)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(overrides, indent=2, ensure_ascii=False), encoding="utf-8")
    compact_errors = sorted(set(yt_errors))
    _write_report(report, benches, overrides, manual, yt_cache, args.enrich_live, compact_errors)
    print(f"benchmarks={len(benches)}")
    print(f"overrides={out}")
    print(f"report={report}")
    print(f"yt_cache={yt_cache}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
