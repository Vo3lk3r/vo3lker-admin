from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

STOPWORDS = {
    "und",
    "oder",
    "der",
    "die",
    "das",
    "ein",
    "eine",
    "mit",
    "fuer",
    "für",
    "wie",
    "warum",
    "mehr",
    "dein",
    "deine",
    "jetzt",
    "nicht",
    "ist",
    "von",
    "im",
    "in",
    "zu",
    "auf",
    "den",
    "dem",
    "des",
}


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _tokenize(text: str) -> list[str]:
    words = re.findall(r"\b[0-9A-Za-zÄÖÜäöüß-]{3,}\b", text.lower())
    return [w for w in words if w not in STOPWORDS]


def _read_json(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _collect_titles(root: Path) -> list[str]:
    titles: list[str] = []
    manual = _read_json(root / "docs" / "youtube_factory" / "BENCHMARK_MANUAL_TITLES.json")
    if isinstance(manual, dict):
        for values in manual.values():
            if isinstance(values, list):
                titles.extend([str(v).strip() for v in values if str(v).strip()])
    cache = _read_json(root / "docs" / "youtube_factory" / "BENCHMARK_YTDLP_CACHE.json")
    if isinstance(cache, dict):
        for title in cache.values():
            t = str(title).strip()
            if t:
                titles.append(t)
    return titles


def _collect_manifests(dist_root: Path, window: int) -> list[dict]:
    pairs: list[tuple[float, Path]] = []
    for p in dist_root.glob("*/run_manifest.json"):
        pairs.append((p.stat().st_mtime, p))
    for p in (dist_root / "_quarantine").glob("*/run_manifest.json"):
        pairs.append((p.stat().st_mtime, p))
    pairs.sort(key=lambda x: x[0], reverse=True)
    out: list[dict] = []
    for _, p in pairs[: max(1, window)]:
        try:
            out.append(json.loads(p.read_text(encoding="utf-8")))
        except Exception:
            continue
    return out


def _build(manifests: list[dict], benchmark_titles: list[str]) -> dict:
    style_counter: Counter[str] = Counter()
    token_counter: Counter[str] = Counter()
    topic_tokens: Counter[str] = Counter()

    for m in manifests:
        style = str(m.get("inputs", {}).get("style", "unknown")).strip() or "unknown"
        style_counter[style] += 1
        topic = str(m.get("inputs", {}).get("topic_text", "")).strip()
        for t in _tokenize(topic):
            topic_tokens[t] += 1
            token_counter[t] += 1
        desc = str(m.get("checks", {}).get("qa_metrics", {}).get("hook", {}).get("first_line", "")).strip()
        for t in _tokenize(desc):
            token_counter[t] += 1

    benchmark_token_counter: Counter[str] = Counter()
    for title in benchmark_titles:
        for t in _tokenize(title):
            benchmark_token_counter[t] += 1

    shared = []
    for token, count in benchmark_token_counter.most_common(50):
        if token in token_counter:
            shared.append({"token": token, "internal_count": int(token_counter[token]), "benchmark_count": int(count)})

    top_style = style_counter.most_common(1)[0][0] if style_counter else "unknown"
    actions = [
        f"prioritize_style:{top_style}",
        "create_3_topics_from_top_shared_tokens",
        "rerun_bandit_allocator_after_next_batch",
    ]

    return {
        "runs_analyzed": len(manifests),
        "benchmark_titles_analyzed": len(benchmark_titles),
        "style_momentum": [{"style": k, "runs": int(v)} for k, v in style_counter.most_common(5)],
        "top_internal_tokens": [{"token": k, "count": int(v)} for k, v in token_counter.most_common(15)],
        "top_topic_tokens": [{"token": k, "count": int(v)} for k, v in topic_tokens.most_common(15)],
        "top_shared_benchmark_tokens": shared[:15],
        "recommended_next_style": top_style,
        "actions": actions,
    }


def _write_md(path: Path, payload: dict) -> None:
    lines = [
        "# YouTube Trend Radar",
        "",
        f"- runs_analyzed: {payload.get('runs_analyzed', 0)}",
        f"- benchmark_titles_analyzed: {payload.get('benchmark_titles_analyzed', 0)}",
        f"- recommended_next_style: {payload.get('recommended_next_style', 'unknown')}",
        "",
        "## Style Momentum",
    ]
    for row in payload.get("style_momentum", []):
        lines.append(f"- {row['style']}: runs={row['runs']}")
    lines.extend(["", "## Top Shared Tokens (Internal vs Benchmark)"])
    for row in payload.get("top_shared_benchmark_tokens", []):
        lines.append(f"- {row['token']}: internal={row['internal_count']}, benchmark={row['benchmark_count']}")
    lines.extend(["", "## Actions"])
    for action in payload.get("actions", []):
        lines.append(f"- {action}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build trend radar from internal runs and benchmark titles.")
    parser.add_argument("--window", type=int, default=30)
    parser.add_argument("--json-out", default="output/autopilot/trend_radar.json")
    parser.add_argument("--md-out", default="output/autopilot/trend_radar.md")
    args = parser.parse_args()

    root = _repo_root()
    manifests = _collect_manifests(root / "dist", args.window)
    benchmark_titles = _collect_titles(root)
    payload = _build(manifests, benchmark_titles)

    json_out = root / args.json_out
    md_out = root / args.md_out
    json_out.parent.mkdir(parents=True, exist_ok=True)
    json_out.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(md_out, payload)
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
