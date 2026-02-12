#!/usr/bin/env python3
"""
Autopilot Dashboard - Web-basiertes Monitoring für Autopilot-Läufe
Zeigt realtime Metriken, Logs und Status vom vo3lkr Autopilot System
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any

try:
    import urllib.parse
    from http.server import HTTPServer, SimpleHTTPRequestHandler
except ImportError:
    print("Error: Required modules not available")
    sys.exit(1)


class AutopilotDashboardHandler(SimpleHTTPRequestHandler):
    """HTTP Handler für Autopilot Dashboard"""

    repo_root = Path.cwd()

    def do_GET(self):  # noqa: N802
        """Handle GET requests"""
        path = urllib.parse.urlparse(self.path).path

        # API Endpoints
        if path == "/api/status":
            self.send_json(self.get_latest_status())
        elif path == "/api/runs":
            self.send_json(self.get_recent_runs())
        elif path == "/api/kpi":
            self.send_json(self.get_kpi())
        elif path.startswith("/api/run/"):
            run_id = path.split("/")[-1]
            self.send_json(self.get_run_details(run_id))
        elif path == "/":
            self.send_html(self.get_dashboard_html())
        else:
            self.send_error(404)

    def send_json(self, data: Any):
        """Send JSON response"""
        self.send_response(200)
        self.send_header("Content-type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def send_html(self, html: str):
        """Send HTML response"""
        self.send_response(200)
        self.send_header("Content-type", "text/html")
        self.end_headers()
        self.wfile.write(html.encode())

    @classmethod
    def get_latest_status(cls) -> dict[str, Any]:
        """Get latest autopilot status"""
        output_dir = cls.repo_root / "output"
        summary_files = sorted(output_dir.glob("AUTOPILOT_SUMMARY_*.json"), reverse=True)

        if summary_files:
            try:
                with open(summary_files[0]) as f:
                    return json.load(f)
            except Exception:
                return {"error": "Failed to load summary"}

        return {"status": "no_runs", "message": "No autopilot runs found"}

    @classmethod
    def get_recent_runs(cls) -> list:
        """Get list of recent autopilot runs"""
        output_dir = cls.repo_root / "output"
        runs = []

        summary_files = sorted(output_dir.glob("AUTOPILOT_SUMMARY_*.json"), reverse=True)[:20]

        for f in summary_files:
            try:
                with open(f) as fp:
                    data = json.load(fp)
                    runs.append(
                        {
                            "run_id": data.get("run_id"),
                            "status": data.get("status"),
                            "started_at": data.get("started_at"),
                            "counts": data.get("counts", {}),
                        }
                    )
            except Exception:
                continue

        return runs

    @classmethod
    def get_run_details(cls, run_id: str) -> dict[str, Any]:
        """Get details for specific run"""
        run_dir = cls.repo_root / "output" / "autopilot_runs" / run_id
        details = {"run_id": run_id}

        # Summary JSON
        summary_file = list(cls.repo_root.glob(f"output/AUTOPILOT_SUMMARY_{run_id}.json"))
        if summary_file:
            try:
                with open(summary_file[0]) as f:
                    details["summary"] = json.load(f)
            except Exception:
                pass

        # Logs
        if run_dir.exists():
            log_file = run_dir / "autopilot.log"
            if log_file.exists():
                try:
                    with open(log_file) as f:
                        details["log"] = f.read()
                except Exception:
                    pass

        return details

    @classmethod
    def get_kpi(cls) -> dict[str, Any]:
        data: dict[str, Any] = {}
        qpath = cls.repo_root / "output" / "autopilot" / "quality_regression.json"
        if qpath.exists():
            try:
                data["youtube_quality"] = json.loads(qpath.read_text(encoding="utf-8"))
            except Exception:
                data["youtube_quality"] = {}
        reg = cls.repo_root / "output" / "autopilot" / "master_runs.jsonl"
        if reg.exists():
            try:
                lines = [line for line in reg.read_text(encoding="utf-8").splitlines() if line.strip()]
                runs = [json.loads(line) for line in lines[-20:]]
                ok = sum(1 for r in runs if r.get("status") == "ok")
                data["master"] = {
                    "total_runs": len(runs),
                    "pass_rate": (ok / max(1, len(runs))),
                    "fail_count": len(runs) - ok,
                    "latest_mode": runs[-1].get("mode") if runs else "",
                    "fail_streak": sum(1 for r in reversed(runs) if r.get("status") != "ok"),
                }
            except Exception:
                data["master"] = {}
        return data

    @staticmethod
    def get_dashboard_html() -> str:
        """Generate dashboard HTML"""
        return """
<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>VO3LK3R Autopilot Dashboard</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: #333;
            min-height: 100vh;
            padding: 20px;
        }
        .container { max-width: 1200px; margin: 0 auto; }
        .header {
            background: white;
            border-radius: 8px;
            padding: 30px;
            margin-bottom: 20px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }
        .header h1 { color: #667eea; margin-bottom: 10px; }
        .status-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-bottom: 20px;
        }
        .status-card {
            background: white;
            border-radius: 8px;
            padding: 20px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }
        .status-card h3 { color: #666; font-size: 12px; text-transform: uppercase; margin-bottom: 8px; }
        .status-card .value { font-size: 24px; font-weight: bold; color: #667eea; }
        .status-card.success .value { color: #10b981; }
        .status-card.error .value { color: #ef4444; }
        .status-card.warning .value { color: #f59e0b; }
        .recent-runs {
            background: white;
            border-radius: 8px;
            padding: 20px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }
        .recent-runs h2 { color: #667eea; margin-bottom: 15px; }
        .run-item {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 12px 0;
            border-bottom: 1px solid #eee;
            font-size: 14px;
        }
        .run-item:last-child { border-bottom: none; }
        .run-status {
            font-weight: bold;
            padding: 4px 8px;
            border-radius: 4px;
        }
        .run-status.ok { background: #d1fae5; color: #065f46; }
        .run-status.fail { background: #fee2e2; color: #7f1d1d; }
        .refresh-btn {
            background: #667eea;
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 6px;
            cursor: pointer;
            font-size: 14px;
            margin-top: 10px;
        }
        .refresh-btn:hover { background: #5568d3; }
        .loading { text-align: center; color: #999; padding: 20px; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🚀 VO3LK3R Autopilot Dashboard</h1>
            <p id="updated">Updating...</p>
        </div>

        <div class="status-grid" id="status-grid"></div>

        <div class="recent-runs">
            <h2>Recent Runs</h2>
            <div id="runs-list" class="loading">Loading...</div>
            <button class="refresh-btn" onclick="location.reload()">🔄 Refresh</button>
        </div>
    </div>

    <script>
        async function updateDashboard() {
            try {
                const status = await fetch('/api/status').then(r => r.json());
                const runs = await fetch('/api/runs').then(r => r.json());
                const kpi = await fetch('/api/kpi').then(r => r.json());

                updateStatusCards(status, kpi);
                updateRunsList(runs);
                document.getElementById('updated').textContent =
                    'Last updated: ' + new Date().toLocaleString();
            } catch (e) {
                console.error('Error updating dashboard:', e);
            }
        }

        function updateStatusCards(status, kpi) {
            const grid = document.getElementById('status-grid');
            grid.innerHTML = '';

            if (status.status === 'no_runs') {
                grid.innerHTML = '<p class="loading">No autopilot runs yet</p>';
                return;
            }

            const cards = [
                {label: 'Status', value: status.status?.toUpperCase(),
                 cls: status.status === 'ok' ? 'success' : 'error'},
                {label: 'Run ID', value: status.run_id?.substring(0,8)},
                {label: 'Ingested', value: status.counts?.ingested_count || 0},
                {label: 'Built', value: status.counts?.built_count || 0},
                {label: 'Casepacks', value: status.counts?.casepacks_count || 0},
                {label: 'Errors', value: status.counts?.errors_count || 0,
                 cls: (status.counts?.errors_count || 0) > 0 ? 'error' : 'success'}
            ];
            if (kpi?.youtube_quality) {
                cards.push({label: 'YT Pass Rate', value: ((kpi.youtube_quality.pass_rate || 0) * 100).toFixed(1) + '%', cls: 'success'});
                cards.push({label: 'YT Avg Score', value: (kpi.youtube_quality.avg_quality_score || 0).toFixed(1), cls: 'warning'});
                cards.push({label: 'YT Degraded', value: (kpi.youtube_quality.degraded ? 'YES' : 'NO'), cls: (kpi.youtube_quality.degraded ? 'error' : 'success')});
            }
            if (kpi?.master) {
                cards.push({label: 'Master Pass(20)', value: ((kpi.master.pass_rate || 0) * 100).toFixed(1) + '%', cls: 'success'});
                cards.push({label: 'Master Fail Streak', value: (kpi.master.fail_streak || 0), cls: (kpi.master.fail_streak > 0 ? 'warning' : 'success')});
            }

            cards.forEach(card => {
                const el = document.createElement('div');
                el.className = 'status-card ' + (card.cls || '');
                el.innerHTML = `<h3>${card.label}</h3><div class="value">${card.value}</div>`;
                grid.appendChild(el);
            });
        }

        function updateRunsList(runs) {
            const list = document.getElementById('runs-list');
            if (!runs || runs.length === 0) {
                list.innerHTML = '<p class="loading">No runs found</p>';
                return;
            }

            list.innerHTML = runs.map(run => `
                <div class="run-item">
                    <span>${run.started_at}</span>
                    <span class="run-status ${run.status}">${run.status.toUpperCase()}</span>
                    <span>${run.counts?.built_count || 0} built</span>
                </div>
            `).join('');
        }

        // Update on load and every 30 seconds
        updateDashboard();
        setInterval(updateDashboard, 30000);
    </script>
</body>
</html>
        """


def main():
    parser = argparse.ArgumentParser(description="VO3LK3R Autopilot Dashboard")
    parser.add_argument("--port", "-p", type=int, default=8080, help="Port to run dashboard on (default: 8080)")
    parser.add_argument("--host", default="localhost", help="Host to bind to (default: localhost)")

    args = parser.parse_args()

    AutopilotDashboardHandler.repo_root = Path.cwd()

    server = HTTPServer((args.host, args.port), AutopilotDashboardHandler)

    print(f"""
╔══════════════════════════════════════════════════════════════╗
║         VO3LK3R AUTOPILOT DASHBOARD                          ║
╚══════════════════════════════════════════════════════════════╝

🌐 Dashboard: http://{args.host}:{args.port}
📊 API Status: http://{args.host}:{args.port}/api/status
📋 API Runs:   http://{args.host}:{args.port}/api/runs

Press Ctrl+C to stop
    """)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n✅ Dashboard stopped")
        server.shutdown()


if __name__ == "__main__":
    main()
