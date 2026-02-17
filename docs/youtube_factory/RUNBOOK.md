# YouTube Factory Runbook

## Smoke Run
```powershell
.\.venv\Scripts\python.exe -m youtube_factory.pipeline.run --topic input/topic.md
```

## TTS Provider Selection
```powershell
# Auto (tries pyttsx3, otherwise offline synth fallback)
.\.venv\Scripts\python.exe -m youtube_factory.pipeline.run --topic input/topic.md --tts-provider auto

# Force deterministic synth fallback
.\.venv\Scripts\python.exe -m youtube_factory.pipeline.run --topic input/topic.md --tts-provider offline_synth
```

## Style Profiles
```powershell
# Mystery / provocative format
.\.venv\Scripts\python.exe -m youtube_factory.pipeline.run --topic input/topic.md --style mystery_shock

# Spiritual / long-form calm pacing
.\.venv\Scripts\python.exe -m youtube_factory.pipeline.run --topic input/topic.md --style spiritual_deep

# Urban / high-impact direct tone
.\.venv\Scripts\python.exe -m youtube_factory.pipeline.run --topic input/topic.md --style urban_impact

# Tech authority (AI explainers / skill-focused)
.\.venv\Scripts\python.exe -m youtube_factory.pipeline.run --topic input/topic.md --style tech_authority
```

## Batch Processing
```powershell
.\.venv\Scripts\python.exe -m youtube_factory.pipeline.batch_run --topics input/topics.txt --style tech_authority --limit 3
```

## Expected Result
- Console prints `run_id=...` and `qa=PASS`.
- Artifacts in `dist/<run_id>/`:
  - `video_16x9.mp4`
  - `video_9x16.mp4`
  - `voice.wav`
  - `script.txt`
  - `captions.srt`
  - `thumbnail.png`
  - `metadata.json`
  - `QA_REPORT.md`
  - `run_manifest.json`

## Logs
- Step logs: `youtube_factory/logs/<run_id>_*.json`
- Chapter data: `youtube_factory/runs/<run_id>/chapters.json`
- Loudness method in report: `ffmpeg_loudnorm` (preferred) or `rms_proxy` fallback.
- Caption mode in manifest: `phrase_weighted_chunking`.
- Caption pacing gate: average CPS <= 17 and max CPS <= 24.
- Thumbnail score and chapter quality are part of QA.
- Quality score (0-100) is reported and must pass >= 80.
- Thumbnail A/B: `thumbnail_v1.png` bis `thumbnail_v3.png` werden erzeugt, bestes Ergebnis wird als `thumbnail.png` gesetzt.
- Upload-Kit wird unter `dist/<run_id>/upload_kit/` erzeugt:
  - `title_candidates.txt`
  - `description.txt`
  - `hashtags.txt`
  - `chapters.txt`

## Local Test Command
```powershell
.\.venv\Scripts\python.exe -m pytest tests/youtube_factory -q
```
