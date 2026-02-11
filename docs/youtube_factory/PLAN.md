# VO3LK3R Faceless-First YouTube Factory Plan

## Step 1: Repo Scan (Result)
- Existing related assets found:
  - `youtube_pipeline/tools/ffmpeg/ffmpeg-release-essentials.zip`
  - `youtube_pipeline/youtube_pipeline/logs/*.json` (prior pipeline traces)
- Existing Python media stack:
  - Available: `numpy`, `moviepy`, `PIL`
  - Missing in current venv: `pydub`, `opencv_python`
- Existing `dist/` folder is present and reused as canonical run output path.

## MVP Scope (3-5 Stages)
1. Foundation + Contracts
   - Create `youtube_factory/` package with deterministic run IDs and manifest writer.
2. Faceless Core Generation
   - Script generator (German retention format), offline TTS fallback, SRT generator.
3. Visual + Rendering
   - Motion-text-first visuals with Pillow + MoviePy.
   - Export both `16:9` and `9:16`.
4. Packaging + QA Gates
   - Thumbnail, metadata, QA checks (loudness proxy, peak, duration, caption/output presence).
5. Smoke + Tests
   - Run one full demo from `input/topic.md` and validate with focused unit tests.

## Tooling Decision
- Offline-first implementation uses:
  - Python stdlib (`wave`, `json`, `pathlib`, `datetime`)
  - `numpy` (audio synthesis/analysis)
  - `Pillow` (frames + thumbnails)
  - `moviepy` (timeline + mp4 render)
- No paid service and no mandatory external API.

## Missing Dependencies (Optional Enhancements)
- `pydub` (better mastering/de-esser chain)
- `opencv-python` (advanced visual transitions and scene compositing)
- Real local TTS engine optional (e.g. Coqui/Piper) can be plugged in later.

## Current MVP Output Contract (DoD)
Every run writes to `dist/<video_id>/`:
- `video_16x9.mp4`
- `video_9x16.mp4`
- `voice.wav`
- `script.txt`
- `captions.srt`
- `thumbnail.png`
- `metadata.json`
- `QA_REPORT.md`
- `run_manifest.json`
