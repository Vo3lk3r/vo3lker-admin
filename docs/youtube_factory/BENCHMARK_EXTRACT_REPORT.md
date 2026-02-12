# Benchmark Extract Report

- channels: 5
- styles: 4

## Channels
- MaskedCreator2099 -> `mystery_shock` (3 videos, title_samples=0)
- Secret Origins -> `mystery_shock` (3 videos, title_samples=0)
- NextLevelSoulDeutsch -> `spiritual_deep` (3 videos, title_samples=0)
- KIANUSH -> `urban_impact` (3 videos, title_samples=0)
- everlast AI -> `tech_authority` (3 videos, title_samples=3)

## Style Signals
- `mystery_shock`: videos=6, channels=MaskedCreator2099, Secret Origins, question_weight=0.0, number_weight=0.0
- `spiritual_deep`: videos=3, channels=NextLevelSoulDeutsch, question_weight=0.0, number_weight=0.0
- `urban_impact`: videos=3, channels=KIANUSH, question_weight=0.0, number_weight=0.0
- `tech_authority`: videos=3, channels=everlast AI, question_weight=0.0, number_weight=0.333

## Notes
- Source: docs/youtube_factory/CHANNEL_BENCHMARKS.md
- This extraction is deterministic and offline-first.
- Manual title hints: C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check\docs\youtube_factory\BENCHMARK_MANUAL_TITLES.json
- yt cache: C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check\docs\youtube_factory\BENCHMARK_YTDLP_CACHE.json
- live enrich enabled: True
- yt ingest errors: yt_dlp_missing
