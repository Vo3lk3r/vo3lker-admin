# YouTube Factory Runbook

## Smoke Run
```powershell
.\.venv\Scripts\python.exe -m youtube_factory.pipeline.run --topic input/topic.md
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

## Local Test Command
```powershell
.\.venv\Scripts\python.exe -m pytest tests/youtube_factory -q
```
