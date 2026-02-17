# Live Event Capture

Use this flow for real (verified) business signals only.

## 1) Capture Live Events (validated run_id)
```powershell
.\.venv\Scripts\python.exe tools/youtube_live_event_capture.py --run-id 20260212_164222 --event click --source description
.\.venv\Scripts\python.exe tools/youtube_live_event_capture.py --run-id 20260212_164222 --event lead --source description
.\.venv\Scripts\python.exe tools/youtube_live_event_capture.py --run-id 20260212_164222 --event sale --value 49 --source shopify
```

Notes:
- Tool rejects unknown run IDs.
- Events are always saved with `data_quality_tier=live`.
- Output target: `output/autopilot/conversion_events.jsonl`.

## 2) Recompute Live Reports
```powershell
.\.venv\Scripts\python.exe tools/youtube_conversion_report.py --window 20 --tier-filter live --json-out output/autopilot/conversion_report_live.json --md-out output/autopilot/conversion_report_live.md
.\.venv\Scripts\python.exe tools/youtube_live_signal_gate.py --report output/autopilot/conversion_report_live.json --min-live-events 10 --min-live-sales 1 --json-out output/autopilot/live_signal_gate.json
.\.venv\Scripts\python.exe tools/youtube_revenue_winner_pick.py --report output/autopilot/conversion_report_live.json --limit 3 --tier-filter live --json-out output/autopilot/revenue_winner_pick.json --md-out output/autopilot/revenue_winner_pick.md
pwsh ./tools/morning_digest.ps1
```

## 3) Interpretation
- `live_signal_gate.ok=true`: scaling decisions allowed.
- `live_signal_gate.ok=false`: continue collecting verified live events before scaling.
