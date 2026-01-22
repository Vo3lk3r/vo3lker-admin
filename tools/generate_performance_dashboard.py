#!/usr/bin/env python3
"""
Performance Dashboard Generator.

Reads performance history and generates an HTML dashboard with charts and metrics.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import structlog

# Configure logging
logger = structlog.get_logger()


class PerformanceDashboardGenerator:
    def __init__(self, history_path: Path, output_dir: Path):
        self.history_path = history_path
        self.output_dir = output_dir
        self.data: list[dict[str, Any]] = []

    def load_data(self) -> None:
        """Load performance history from JSON file."""
        if not self.history_path.exists():
            logger.warning("History file not found", path=str(self.history_path))
            self.data = []
            return

        try:
            content = self.history_path.read_text(encoding="utf-8")
            history = json.loads(content)
            self.data = history.get("runs", [])
            logger.info("Loaded runs from history", count=len(self.data))
        except json.JSONDecodeError as e:
            logger.error("Failed to parse history file", error=str(e))
            self.data = []

    def generate_json_summary(self) -> Path:
        """Generate a JSON summary of the latest metrics."""
        if not self.data:
            return self.output_dir / "performance_dashboard.json"

        latest = self.data[-1]
        metrics = latest.get("metrics", {})

        summary = {
            "generated_at": datetime.now().isoformat(),
            "latest_run": latest.get("timestamp"),
            "metrics": metrics,
            "status": self._evaluate_governance(metrics),
        }

        output_path = self.output_dir / "performance_dashboard.json"
        output_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        logger.info("Generated JSON summary", path=str(output_path))
        return output_path

    def _evaluate_governance(self, metrics: dict) -> dict:
        """Simple governance check matching PerformanceGovernanceEvaluator logic."""
        violations = []
        verify_total = metrics.get("verify_total_seconds", 0.0)
        hashing_seconds = metrics.get("hashing_seconds", 0.0)
        cache_hit_rate = metrics.get("cache_hit_rate", 0.0)

        # Trigger 1: Hashing High (> 60%)
        if verify_total > 0 and (hashing_seconds / verify_total) > 0.60:
            hashing_pct = (hashing_seconds / verify_total) * 100
            violations.append(f"Hashing time ({hashing_pct:.1f}%) > 60% of total verify time")

        # Trigger 2: Cache Low (< 40%) - Note: metrics usually store 0-100 or 0-1
        # Based on file content seen, it seems to be 0-100 (e.g. 50.0)
        # But let's handle both just in case
        cache_pct = cache_hit_rate
        if cache_hit_rate <= 1.0 and cache_hit_rate > 0:
            cache_pct = cache_hit_rate * 100

        if cache_pct < 40.0:
            violations.append(f"Cache hit rate {cache_pct:.1f}% < 40%")

        return {"status": "pass" if not violations else "partial", "violations": violations}

    def generate_html_report(self) -> Path:
        """Generate an HTML dashboard with Chart.js."""
        timestamps = []
        verify_times = []
        hashing_ratios = []
        cache_hit_rates = []

        # Evaluator timings
        eval_step = []
        eval_data = []
        eval_completion = []
        eval_semantic = []
        eval_gov = []

        for run in self.data:
            ts = run.get("timestamp", "")
            # Shorten timestamp for display
            try:
                dt = datetime.fromisoformat(ts)
                ts_display = dt.strftime("%Y-%m-%d %H:%M")
            except Exception:
                ts_display = ts

            timestamps.append(ts_display)

            m = run.get("metrics", {})
            verify_total = m.get("verify_total_seconds", 0.0)
            hashing = m.get("hashing_seconds", 0.0)

            verify_times.append(verify_total)

            ratio = (hashing / verify_total * 100) if verify_total > 0 else 0.0
            hashing_ratios.append(round(ratio, 2))

            cache_hit_rates.append(m.get("cache_hit_rate", 0.0))

            # Evaluators (handle None)
            eval_step.append(m.get("eval_step_accuracy_seconds") or 0.0)
            eval_data.append(m.get("eval_data_integrity_seconds") or 0.0)
            eval_completion.append(m.get("eval_completion_rate_seconds") or 0.0)
            eval_semantic.append(m.get("eval_semantic_quality_seconds") or 0.0)
            eval_gov.append(m.get("eval_performance_governance_seconds") or 0.0)

        # HTML Template
        html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Vo3lk3r Performance Dashboard</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; color: #333; }}
        .container {{ max_width: 1200px; margin: 0 auto; }}
        .header {{ background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); margin-bottom: 20px; }}
        .card {{ background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); margin-bottom: 20px; }}
        .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(500px, 1fr)); gap: 20px; }}
        h1, h2 {{ margin-top: 0; }}
        .status-pass {{ color: green; font-weight: bold; }}
        .status-partial {{ color: orange; font-weight: bold; }}
        .status-fail {{ color: red; font-weight: bold; }}
        .metric-value {{ font-size: 2em; font-weight: bold; }}
        .metric-label {{ color: #666; }}
        .violation {{ background: #fff3cd; color: #856404; padding: 10px; border-radius: 4px; margin-top: 10px; border: 1px solid #ffeeba; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>Vo3lk3r Performance Dashboard</h1>
            <p>Generated at: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>
        </div>

        <div class="grid">
            <div class="card">
                <h2>Latest Run Status</h2>
                {self._render_latest_status()}
            </div>
            <div class="card">
                <h2>Verification Performance</h2>
                <canvas id="verifyChart"></canvas>
            </div>
        </div>

        <div class="grid">
            <div class="card">
                <h2>Governance Metrics</h2>
                <canvas id="govChart"></canvas>
            </div>
            <div class="card">
                <h2>Evaluator Breakdown</h2>
                <canvas id="evalChart"></canvas>
            </div>
        </div>
    </div>

    <script>
        const timestamps = {json.dumps(timestamps)};

        // Verify Chart
        new Chart(document.getElementById('verifyChart'), {{
            type: 'line',
            data: {{
                labels: timestamps,
                datasets: [{{
                    label: 'Verify Total (s)',
                    data: {json.dumps(verify_times)},
                    borderColor: '#3b82f6',
                    tension: 0.1
                }}]
            }},
            options: {{ responsive: true }}
        }});

        // Governance Chart
        new Chart(document.getElementById('govChart'), {{
            type: 'line',
            data: {{
                labels: timestamps,
                datasets: [
                    {{
                        label: 'Hashing Ratio (%)',
                        data: {json.dumps(hashing_ratios)},
                        borderColor: '#ef4444',
                        yAxisID: 'y',
                    }},
                    {{
                        label: 'Cache Hit Rate (%)',
                        data: {json.dumps(cache_hit_rates)},
                        borderColor: '#10b981',
                        yAxisID: 'y',
                    }}
                ]
            }},
            options: {{
                responsive: true,
                scales: {{
                    y: {{ beginAtZero: true, max: 100 }}
                }},
                plugins: {{
                    annotation: {{
                        annotations: {{
                            line1: {{
                                type: 'line',
                                yMin: 60,
                                yMax: 60,
                                borderColor: 'rgba(239, 68, 68, 0.5)',
                                borderDash: [5, 5],
                                label: {{ content: 'Hashing Limit (60%)', enabled: true }}
                            }},
                            line2: {{
                                type: 'line',
                                yMin: 40,
                                yMax: 40,
                                borderColor: 'rgba(16, 185, 129, 0.5)',
                                borderDash: [5, 5],
                                label: {{ content: 'Cache Min (40%)', enabled: true }}
                            }}
                        }}
                    }}
                }}
            }}
        }});

        // Evaluator Chart
        new Chart(document.getElementById('evalChart'), {{
            type: 'bar',
            data: {{
                labels: timestamps,
                datasets: [
                    {{ label: 'Step Accuracy', data: {json.dumps(eval_step)}, backgroundColor: '#6366f1' }},
                    {{ label: 'Data Integrity', data: {json.dumps(eval_data)}, backgroundColor: '#8b5cf6' }},
                    {{ label: 'Completion Rate', data: {json.dumps(eval_completion)}, backgroundColor: '#d946ef' }},
                    {{ label: 'Semantic Quality', data: {json.dumps(eval_semantic)}, backgroundColor: '#f43f5e' }},
                    {{ label: 'Governance', data: {json.dumps(eval_gov)}, backgroundColor: '#f97316' }}
                ]
            }},
            options: {{
                responsive: true,
                scales: {{
                    x: {{ stacked: true }},
                    y: {{ stacked: true, title: {{ display: true, text: 'Seconds' }} }}
                }}
            }}
        }});
    </script>
</body>
</html>
"""
        output_path = self.output_dir / "performance_dashboard.html"
        output_path.write_text(html_content, encoding="utf-8")
        logger.info(f"Generated HTML dashboard: {output_path}")
        return output_path

    def _render_latest_status(self) -> str:
        if not self.data:
            return "<p>No data available</p>"

        latest = self.data[-1]
        metrics = latest.get("metrics", {})
        gov = self._evaluate_governance(metrics)

        status_class = f"status-{gov['status']}"
        html = f"""
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <div>
                <span class="metric-label">Status:</span>
                <span class="{status_class}" style="font-size: 1.5em;">{gov["status"].upper()}</span>
            </div>
            <div>
                <span class="metric-label">Verify Time:</span>
                <span class="metric-value">{metrics.get("verify_total_seconds", 0):.2f}s</span>
            </div>
        </div>
        """

        if gov["violations"]:
            html += "<h3>Violations</h3>"
            for v in gov["violations"]:
                html += f'<div class="violation">⚠️ {v}</div>'

        return html


def main():
    root = Path(__file__).parent.parent
    history_path = root / "output" / "performance_history.json"
    output_dir = root / "output"

    if not history_path.exists():
        logger.error(f"Performance history not found at {history_path}")
        return

    generator = PerformanceDashboardGenerator(history_path, output_dir)
    generator.load_data()
    generator.generate_json_summary()
    generator.generate_html_report()


if __name__ == "__main__":
    main()
