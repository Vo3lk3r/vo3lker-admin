# VO3LK3R Health Report

- Generated at: `2026-03-05T11:25:48.135660+00:00`

- SYSTEM OK
- DASHBOARD ERROR
- RUNNERS OK
- QUEUE OK
- LOGS OK
- SCRIPTS OK
- API ERROR

## Details
- SYSTEM: `{"cpu": {"cores": 24}, "ram": {"total_mb": 32113, "used_mb": 24911, "free_mb": 7201}, "disk": {"total_gb": 1877.84, "used_gb": 471.95, "free_gb": 1405.89}}`
- DASHBOARD: `{"ok": false, "port": 8787, "url": "http://127.0.0.1:8787/api/status", "status_code": 0, "error": "[WinError 10061] Es konnte keine Verbindung hergestellt werden, da der Zielcomputer die Verbindung verweigerte"}`
- RUNNERS: `{"ok": true, "count": 4}`
- QUEUE: `{"ok": true, "length": 15}`
- LOGS: `{"ok": true, "files": [{"path": "C:\\Users\\volke\\Vo3lk3r\\01_CORE\\monitoring\\logs\\server.log", "exists": true, "size_bytes": 319}, {"path": "C:\\Users\\volke\\Vo3lk3r\\01_CORE\\monitoring\\logs\\runner.log", "exists": true, "size_bytes": 645}, {"path": "C:\\Users\\volke\\Vo3lk3r\\01_CORE\\monitoring\\logs\\self_heal.log", "exists": true, "size_bytes": 2004}]}`
- SCRIPTS: `{"ok": true, "files": [{"path": "C:\\Users\\volke\\Vo3lk3r\\01_CORE\\monitoring\\scripts\\start_dashboard.ps1", "exists": true}, {"path": "C:\\Users\\volke\\Vo3lk3r\\01_CORE\\monitoring\\scripts\\stop_dashboard.ps1", "exists": true}, {"path": "C:\\Users\\volke\\Vo3lk3r\\01_CORE\\monitoring\\scripts\\healthcheck.ps1", "exists": true}]}`
- API: `{"ok": false, "checks": [{"path": "/api/status", "url": "http://127.0.0.1:8787/api/status", "ok": false, "status_code": 0, "error": "[WinError 10061] Es konnte keine Verbindung hergestellt werden, da der Zielcomputer die Verbindung verweigerte"}, {"path": "/api/actions", "url": "http://127.0.0.1:8787/api/actions", "ok": false, "status_code": 0, "error": "[WinError 10061] Es konnte keine Verbindung hergestellt werden, da der Zielcomputer die Verbindung verweigerte"}]}`

## Repair Suggestions
- Run: pwsh -File .\01_CORE\monitoring\scripts\ensure_dashboard.ps1
- Restart dashboard and recheck /api/status and /api/actions
