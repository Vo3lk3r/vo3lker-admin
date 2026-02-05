"""
Performance Trends Dashboard for vo3lkr pipeline.

This script generates an interactive HTML dashboard from performance history.
Features:
- Verify runtime trend chart (30-day history)
- Hashing ratio trend with budget lines
- Cache hit rate trend with warning threshold
- Governance trigger alerts
- P95 regression detection visualization

Run with:
  python tools/performance_dashboard.py [--history output/performance_history.json] [--output output/performance_dashboard.html]
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

# Ensure repo root on sys.path when run as a script from /tools
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def load_performance_history(history_path: Path, days: int = 30) -> list[dict]:
    """Load performance history from JSON file."""
    try:
        from src.performance_metrics import load_performance_history as load_history

        return load_history(history_path, days=days)
    except ImportError:
        # Fallback: direct JSON load
        if not history_path.exists():
            return []
        try:
            data = json.loads(history_path.read_text(encoding="utf-8"))
            runs = data.get("runs", [])
            return runs[-days:] if days else runs
        except Exception:
            return []


def generate_performance_dashboard(history: list[dict], output_path: Path) -> None:
    import html

    """Generate HTML dashboard from performance history."""

    # Extract data for charts
    timestamps = []
    verify_times = []
    hashing_ratios = []
    cache_hit_rates = []
    files_per_sec = []
    # Phase 8.3 eval fields
    eval_total_seconds_list = []
    evaluator_durations_list = []  # List of dicts
    governance_violations_list = []
    all_violations_log = []
    eval_pass_rates = []
    # Phase 8.3 breakdown
    evaluator_names = set()

    for run in history:
        metrics = run.get("metrics", {})
        ts_str = run.get("timestamp", "")
        try:
            ts = datetime.fromisoformat(ts_str)
            safe_ts = html.escape(ts.strftime("%Y-%m-%d %H:%M"))
            timestamps.append(safe_ts)
        except Exception:
            safe_ts = html.escape(str(ts_str))
            timestamps.append(safe_ts)

        verify_times.append(metrics.get("verify_total_seconds", 0.0))
        hashing_ratios.append(metrics.get("hashing_ratio_percent", 0.0))
        cache_hit_rate = metrics.get("cache_hit_rate", 0.0)
        # Handle case where cache_hit_rate might be a string (from older versions)
        if isinstance(cache_hit_rate, str):
            try:
                cache_hit_rate = float(cache_hit_rate.replace("%", ""))
            except ValueError:
                cache_hit_rate = 0.0
        cache_hit_rates.append(cache_hit_rate)
        files_per_sec.append(metrics.get("files_per_second", 0.0))

        # Phase 8.3: eval fields (optional for backward compat)
        eval_total = metrics.get("eval_seconds", 0.0)
        eval_total_seconds_list.append(eval_total)

        durations = metrics.get("evaluator_durations", {})
        evaluator_durations_list.append(durations)
        for name in durations:
            evaluator_names.add(name)

        # Phase 8.4: Governance violations
        violations = run.get("governance_violations", [])
        if not violations:
            gov = run.get("governance", {})
            violations = gov.get("triggers_violated", [])

        governance_violations_list.append(len(violations))
        if violations:
            all_violations_log.append({"timestamp": safe_ts, "violations": violations})

        # Pass rate from evaluation results if available
        eval_pass_rates.append(run.get("eval_pass_rate", 0.0))

    # Calculate statistics
    last_forecast = {}
    [len(run.get("governance_violations", [])) for run in history]
    healing_actions = [run.get("healing_actions", []) for run in history]

    # Flatten healing actions for summary
    all_healing = []
    for run_actions in healing_actions:
        all_healing.extend(run_actions)

    if history:
        last_run = history[-1]
        gov = last_run.get("governance", {})
        last_forecast = gov.get("forecast", {})

    if verify_times:
        avg_verify = sum(verify_times) / len(verify_times)
        last_verify = verify_times[-1]
    else:
        avg_verify = last_verify = 0.0

    if hashing_ratios:
        last_hashing = hashing_ratios[-1]
    else:
        last_hashing = 0.0

    if cache_hit_rates:
        last_cache = cache_hit_rates[-1]
    else:
        last_cache = 0.0

    # Check for alerts
    alerts = []
    if last_verify > avg_verify * 1.5:
        alerts.append(
            {
                "type": "P95 Regression",
                "message": f"Verify time {last_verify:.2f}s is 50% above 7-day avg ({avg_verify:.2f}s)",
                "severity": "high",
            }
        )
    if last_hashing > 5.0:
        alerts.append(
            {
                "type": "Hashing Ratio",
                "message": f"Hashing takes {last_hashing:.1f}% of verify time (warning: >5%)",
                "severity": "medium",
            }
        )
    if 0 < last_cache < 80.0:
        alerts.append(
            {
                "type": "Cache Hit Rate",
                "message": f"Cache hit rate {last_cache:.1f}% below 80% target",
                "severity": "medium",
            }
        )

    # Generate JavaScript data
    js_timestamps = json.dumps(timestamps)
    js_verify_times = json.dumps(verify_times)
    js_hashing_ratios = json.dumps(hashing_ratios)
    js_cache_hit_rates = json.dumps(cache_hit_rates)
    js_forecast = json.dumps(last_forecast)

    # Phase 13.2: Z-Score data for anomaly detection chart
    z_scores = []
    if len(verify_times) >= 2:
        try:
            from src.performance_metrics import calculate_z_scores

            z_scores = calculate_z_scores(verify_times)
        except Exception:
            mean = sum(verify_times) / len(verify_times)
            # Fallback std dev if src isn't importable
            variance = sum((v - mean) ** 2 for v in verify_times) / max(len(verify_times) - 1, 1)
            stdev = variance**0.5
            if stdev == 0:
                z_scores = [0.0 for _ in verify_times]
            else:
                z_scores = [(v - mean) / stdev for v in verify_times]
    js_z_scores = json.dumps([round(z, 2) for z in z_scores])

    # Phase 8.3: Evaluator Breakdown Data
    evaluator_traces = []
    # Sort names for consistent color assignment
    sorted_eval_names = sorted(evaluator_names)

    # Color palette for evaluators
    colors = [
        "#667eea",
        "#764ba2",
        "#17a2b8",
        "#28a745",
        "#ffc107",
        "#dc3545",
        "#fd7e14",
        "#20c997",
        "#e83e8c",
        "#6f42c1",
    ]

    for i, name in enumerate(sorted_eval_names):
        y_values = []
        for durations in evaluator_durations_list:
            y_values.append(durations.get(name, 0.0))

        color = colors[i % len(colors)]
        evaluator_traces.append(
            {
                "x": timestamps,  # Will be JSON dumped later if needed, but here we construct the object directly
                "y": y_values,
                "name": name,
                "type": "bar",
                "marker": {"color": color},
            }
        )

    js_evaluator_traces = json.dumps(evaluator_traces)

    # Build alerts HTML (escape user-controlled values)
    alerts_html = ""
    if last_forecast.get("slope", 0) > 0:
        slope = last_forecast["slope"]
        r2 = last_forecast.get("r_squared", 0)
        color = "#dc3545" if slope > 0.1 else "#fd7e14"
        alerts_html += f"""
        <div class="alert" style="border-left: 4px solid {color}">
            <strong>Trend Analysis</strong>: Performance is changing by <b>{slope:+.3f}s/run</b> (R²={r2:.2f})
        </div>
        """

    if last_forecast.get("z_score") is not None:
        z = last_forecast["z_score"]
        if abs(z) > 2.0:
            color = "#dc3545" if abs(z) > 2.5 else "#ffc107"
            direction = "high" if z > 0 else "low"
            alerts_html += f"""
            <div class="alert" style="border-left: 4px solid {color}">
                <strong>Anomaly Detected (Phase 13)</strong>: Current run is <b>{abs(z):.2f}σ</b> {direction}er than mean.
            </div>
            """

    if alerts:
        for alert in alerts:
            severity_color = {"high": "#dc3545", "medium": "#ffc107", "low": "#17a2b8"}.get(
                alert["severity"], "#6c757d"
            )
            alert_type = html.escape(str(alert["type"]))
            alert_msg = html.escape(str(alert["message"]))
            alerts_html += f"""
            <div class="alert" style="border-left: 4px solid {severity_color}">
                <strong>{alert_type}</strong>: {alert_msg}
            </div>
            """
    else:
        alerts_html = (
            '<div class="alert" style="border-left: 4px solid #28a745">✅ All performance metrics within budget</div>'
        )

    # Build violations log HTML
    violations_log_html = ""
    if all_violations_log:
        violations_log_html = '<div class="chart-container"><h2>🚩 Governance Violations Log</h2>'
        for log in all_violations_log:
            v_list = ", ".join(html.escape(str(v)) for v in log["violations"])
            violations_log_html += f"""
            <div style="margin-bottom: 10px; padding-bottom: 10px; border-bottom: 1px solid #edf2f7;">
                <span style="color: #718096; font-size: 12px;">{log["timestamp"]}</span><br/>
                <span style="color: #dc3545; font-weight: bold;">{v_list}</span>
            </div>
            """
        violations_log_html += "</div>"

    # Phase 12: Healing Actions Log
    healing_log_html = ""
    if all_healing:
        healing_log_html = """
        <div class="chart-container">
            <h2>🛠️ Self-Healing Actions (Phase 12)</h2>
            <p style="font-size: 12px; color: #718096; margin: 10px 0;">Automated corrective actions taken by the governance system</p>
            <div style="max-height: 200px; overflow-y: auto;">
        """
        # Show last 10 actions
        for action in reversed(all_healing[-10:]):
            healing_log_html += f'<div style="padding: 8px; border-bottom: 1px solid #edf2f7; font-size: 14px;"><strong>Action:</strong> {html.escape(action)}</div>'

        healing_log_html += "</div></div>"

    # Generate HTML
    # Escape dashboard metadata for header
    safe_run_count = html.escape(str(len(history)))
    safe_generated = html.escape(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    html_content = f"""<!DOCTYPE html>
<html lang=\"en\">
<head>
    <meta charset=\"UTF-8\">
    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">
    <title>vo3lkr Performance Trends</title>
    <script src=\"https://cdn.plot.ly/plotly-2.27.0.min.js\"></script>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }}
        .container {{
            max-width: 1400px;
            margin: 0 auto;
        }}
        .header {{
            background: white;
            border-radius: 12px;
            padding: 30px;
            margin-bottom: 20px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        }}
        .header h1 {{
            color: #2d3748;
            font-size: 32px;
            margin-bottom: 10px;
        }}
        .header .subtitle {{
            color: #718096;
            font-size: 16px;
        }}
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-bottom: 20px;
        }}
        .stat-card {{
            background: white;
            border-radius: 12px;
            padding: 20px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        }}
        .stat-card .label {{
            color: #718096;
            font-size: 12px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-bottom: 5px;
        }}
        .stat-card .value {{
            color: #2d3748;
            font-size: 28px;
            font-weight: bold;
        }}
        .stat-card .sub {{
            color: #a0aec0;
            font-size: 14px;
            margin-top: 5px;
        }}
        .chart-container {{
            background: white;
            border-radius: 12px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        }}
        .chart-container h2 {{
            color: #2d3748;
            font-size: 20px;
            margin-bottom: 15px;
        }}
        .alert {{
            background: white;
            border-radius: 12px;
            padding: 15px;
            margin-bottom: 10px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        }}
        .footer {{
            text-align: center;
            color: white;
            padding: 20px;
            font-size: 14px;
        }}
    </style>
</head>
<body>
    <div class=\"container\">
        <div class=\"header\">
            <h1>⚡ Performance Trends Dashboard</h1>
            <div class=\"subtitle\">
                vo3lkr pipeline performance metrics • Last {safe_run_count} runs
                • Generated: {safe_generated}
            </div>
        </div>
        <div id="plotly-warning" class="alert" style="display: none;">
            <strong>Plotly not loaded.</strong> Charts may be unavailable (offline or CDN blocked).
        </div>
        <div class=\"stats-grid\">
            <div class=\"stat-card\">
                <div class=\"label\">Current Verify Time</div>
                <div class=\"value\">{last_verify:.2f}s</div>
                <div class=\"sub\">Budget: 15s CI</div>
            </div>
            <div class=\"stat-card\">
                <div class=\"label\">7-Day Average</div>
                <div class=\"value\">{avg_verify:.2f}s</div>
                <div class=\"sub\">Target: 10s local</div>
            </div>
            <div class=\"stat-card\">
                <div class=\"label\">Hashing Ratio</div>
                <div class=\"value\">{last_hashing:.1f}%</div>
                <div class=\"sub\">Budget: ≤40%, Warning: >60%</div>
            </div>
            <div class=\"stat-card\">
                <div class=\"label\">Cache Hit Rate</div>
                <div class=\"value\">{last_cache:.1f}%</div>
                <div class=\"sub\">Target: ≥70%</div>
            </div>
        </div>
        <div>
            {alerts_html}
        </div>
        <div class=\"chart-container\">
            <h2>Verify Runtime Trend (30-day)</h2>
            <div id=\"verify-chart\"></div>
        </div>
        <div class=\"chart-container\">
            <h2>Hashing Ratio Trend</h2>
            <div id=\"hashing-chart\"></div>
        </div>
        <div class="chart-container">
            <h2>Cache Hit Rate Trend</h2>
            <div id="cache-chart"></div>
        </div>
        <div class="chart-container">
            <h2>Statistical Anomaly Detection (Z-Score)</h2>
            <div id="zscore-chart"></div>
            <p style="font-size: 12px; color: #718096; margin-top: 10px;">
                Identifies outliers. Values outside [-2.0, 2.0] are flagged as significant anomalies.
            </p>
        </div>
        <!-- Phase 8.3-8.4: New Evaluation Charts -->
        <div class=\"chart-container\" id=\"eval-chart\" style=\"display: none;\">
            <h2>⏱️ Evaluator Total Time Trend (Phase 8.3)</h2>
            <p style=\"font-size: 12px; color: #718096; margin: 10px 0;\">Measures total evaluation runtime including all custom evaluators</p>
        </div>
        <div class=\"chart-container\" id=\"violations-chart\" style=\"display: none;\">
            <h2>⚠️ Governance Violations Timeline (Phase 8.4)</h2>
            <p style=\"font-size: 12px; color: #718096; margin: 10px 0;\">Tracks when performance governance rules trigger (P95 regression, hashing ratio, cache hit rate)</p>
        </div>
        <div class="chart-container" id="passrate-chart" style="display: none;">
            <h2>✅ Evaluation Pass Rate Trend (Phase 8.4)</h2>
            <p style="font-size: 12px; color: #718096; margin: 10px 0;">Percentage of evaluation test scenarios passing</p>
        </div>

        {violations_log_html}
        {healing_log_html}

        <div class="footer">
            vo3lkr performance governance • Measure → Trigger → Optimize
        </div>
    </div>
    <script>
        if (!window.Plotly) {{
            const warning = document.getElementById("plotly-warning");
            if (warning) warning.style.display = "block";
        }}
        // Verify runtime chart
        const verifyData = [
            {{
                x: {js_timestamps},
                y: {js_verify_times},
                type: 'scatter',
                mode: 'lines+markers',
                name: 'Verify Time',
                line: {{ color: '#667eea', width: 2 }},
                marker: {{ size: 6 }}
            }},
            {{
                x: {js_timestamps},
                y: Array({len(timestamps)}).fill(15.0),
                type: 'scatter',
                mode: 'lines',
                name: 'CI Budget (15s)',
                line: {{ color: '#dc3545', width: 2, dash: 'dash' }}
            }},
            {{
                x: {js_timestamps},
                y: Array({len(timestamps)}).fill(10.0),
                type: 'scatter',
                mode: 'lines',
                name: 'Local Target (10s)',
                line: {{ color: '#28a745', width: 2, dash: 'dot' }}
            }}
        ];

        const verifyLayout = {{
            yaxis: {{ title: 'Seconds' }},
            showlegend: true,
            legend: {{ x: 0, y: 1.1, orientation: 'h' }},
            margin: {{ t: 30, b: 50, l: 60, r: 30 }}
        }};

        const forecast = {js_forecast};
        if (forecast.slope && verifyData[0].y.length > 1) {{
            const lastY = verifyData[0].y[verifyData[0].y.length - 1];
            const slope = forecast.slope;
            const trendY = verifyData[0].y.map((_, i) => lastY - (verifyData[0].y.length - 1 - i) * slope);

            verifyData.push({{
                x: {js_timestamps},
                y: trendY,
                type: 'scatter',
                mode: 'lines',
                name: 'Trend Line',
                line: {{ color: 'rgba(118, 75, 162, 0.4)', width: 3, dash: 'dot' }}
            }});
        }}

        Plotly.newPlot('verify-chart', verifyData, verifyLayout, {{responsive: true}});

        // Hashing ratio chart
        const hashingData = [
            {{
                x: {js_timestamps},
                y: {js_hashing_ratios},
                type: 'scatter',
                mode: 'lines+markers',
                name: 'Hashing Ratio',
                line: {{ color: '#764ba2', width: 2 }},
                marker: {{ size: 6 }}
            }},
            {{
                x: {js_timestamps},
                y: Array({len(timestamps)}).fill(40.0),
                type: 'scatter',
                mode: 'lines',
                name: 'Budget (40%)',
                line: {{ color: '#28a745', width: 2, dash: 'dash' }}
            }},
            {{
                x: {js_timestamps},
                y: Array({len(timestamps)}).fill(60.0),
                type: 'scatter',
                mode: 'lines',
                name: 'Warning (60%)',
                line: {{ color: '#ffc107', width: 2, dash: 'dot' }}
            }}
        ];

        const hashingLayout = {{
            yaxis: {{ title: 'Percent' }},
            showlegend: true,
            legend: {{ x: 0, y: 1.1, orientation: 'h' }},
            margin: {{ t: 30, b: 50, l: 60, r: 30 }}
        }};

        Plotly.newPlot('hashing-chart', hashingData, hashingLayout, {{responsive: true}});

        // Cache hit rate chart
        const cacheData = [
            {{
                x: {js_timestamps},
                y: {js_cache_hit_rates},
                type: 'scatter',
                mode: 'lines+markers',
                name: 'Cache Hit Rate',
                line: {{ color: '#17a2b8', width: 2 }},
                marker: {{ size: 6 }},
                fill: 'tozeroy',
                fillcolor: 'rgba(23, 162, 184, 0.1)'
            }},
            {{
                x: {js_timestamps},
                y: Array({len(timestamps)}).fill(70.0),
                type: 'scatter',
                mode: 'lines',
                name: 'Target (70%)',
                line: {{ color: '#28a745', width: 2, dash: 'dash' }}
            }}
        ];

        const cacheLayout = {{
            yaxis: {{ title: 'Percent', range: [0, 100] }},
            showlegend: true,
            legend: {{ x: 0, y: 1.1, orientation: 'h' }},
            margin: {{ t: 30, b: 50, l: 60, r: 30 }}
        }};

        Plotly.newPlot('cache-chart', cacheData, cacheLayout, {{responsive: true}});

        // Phase 13.2: Z-Score chart
        const zScoreData = [
            {{
                x: {js_timestamps},
                y: {js_z_scores},
                type: 'bar',
                name: 'Z-Score',
                marker: {{
                    color: {js_z_scores}.map(z => Math.abs(z) > 2.0 ? '#dc3545' : (Math.abs(z) > 1.5 ? '#ffc107' : '#17a2b8'))
                }}
            }},
            {{
                x: {js_timestamps},
                y: Array({len(timestamps)}).fill(2.0),
                type: 'scatter',
                mode: 'lines',
                name: 'Upper Bound (2.0σ)',
                line: {{color: '#dc3545', width: 1, dash: 'dash' }}
            }},
            {{
                x: {js_timestamps},
                y: Array({len(timestamps)}).fill(-2.0),
                type: 'scatter',
                mode: 'lines',
                name: 'Lower Bound (-2.0σ)',
                line: {{color: '#dc3545', width: 1, dash: 'dash' }}
            }}
        ];

        const zScoreLayout = {{
            yaxis: {{title: 'Standard Deviations (σ)', range: [-5, 5] }},
            showlegend: true,
            legend: {{x: 0, y: 1.1, orientation: 'h' }},
            margin: {{t: 30, b: 50, l: 60, r: 30 }}
        }};

        Plotly.newPlot('zscore-chart', zScoreData, zScoreLayout, {{responsive: true}});

        // Phase 8.3-8.4: Evaluator Durations Trend Chart (if data present)
        const evalTraces = {js_evaluator_traces};
        const evalTotalSeconds = {json.dumps(eval_total_seconds_list)};

        // Use provided traces first (stacked bar), fallback to total line if no detail
        if (evalTraces.length > 0) {{
             // Fix x-axis (it was passed as raw list in Python loop but needs to be the JS array here)
             // Actually, in the Python loop I assigned "x": timestamps which is a list of strings.
             // But js_timestamps is already escaped JSON string of that list.
             // Let's just fix the x-axis for each trace on the client side to match the other charts
             const timestamps = {js_timestamps};
             evalTraces.forEach(trace => trace.x = timestamps);

            const evalLayout = {{
                title: 'Evaluator Duration Breakdown (Stacked)',
                yaxis: {{ title: 'Seconds' }},
                barmode: 'stack',
                showlegend: true,
                legend: {{ x: 0, y: 1.1, orientation: 'h' }},
                margin: {{ t: 30, b: 50, l: 60, r: 30 }}
            }};

            const evalDiv = document.getElementById('eval-chart');
            if (evalDiv) {{
                Plotly.newPlot('eval-chart', evalTraces, evalLayout, {{responsive: true}});
                evalDiv.style.display = 'block';
            }}
        }} else if (evalTotalSeconds.some(x => x > 0)) {{
            // Fallback to total time line chart
            const evalDiv = document.getElementById('eval-chart');
            if (evalDiv) {{
                Plotly.newPlot('eval-chart', [{{
                    x: {js_timestamps},
                    y: evalTotalSeconds,
                    type: 'scatter',
                    mode: 'lines+markers',
                    name: 'Eval Time',
                    line: {{ color: "#e83e8c" }}
                }}], {{
                    title: 'Evaluator Total Runtime',
                    yaxis: {{ title: 'Seconds' }},
                    margin: {{ t: 30, b: 50, l: 60, r: 30 }}
                }}, {{responsive: true}});
                evalDiv.style.display = 'block';
            }}
        }}

        // Phase 8.4: Governance Violations Timeline (if data present)
        const violations = {json.dumps(governance_violations_list)};
        if (violations.some(x => x > 0)) {{
            const violationsData = [{{
                x: {js_timestamps},
                y: violations,
                type: 'bar',
                name: 'Violations',
                marker: {{ color: violations.map(v => v > 0 ? '#dc3545' : '#28a745') }}
            }}];

            const violationsLayout = {{
                title: 'Governance Violations Timeline (Phase 8.4)',
                yaxis: {{ title: 'Violation Count' }},
                showlegend: false,
                margin: {{ t: 30, b: 50, l: 60, r: 30 }}
            }};

            const violationsDiv = document.getElementById('violations-chart');
            if (violationsDiv) {{
                Plotly.newPlot('violations-chart', violationsData, violationsLayout, {{responsive: true}});
                violationsDiv.style.display = 'block';
            }}
        }}

        // Phase 8.4: Eval Pass Rates Trend (if data present)
        const passRates = {json.dumps(eval_pass_rates)};
        if (passRates.some(x => x > 0)) {{
            const passRateData = [{{
                x: {js_timestamps},
                y: passRates,
                type: 'scatter',
                mode: 'lines+markers',
                name: 'Eval Pass Rate',
                line: {{ color: '#28a745', width: 2 }},
                marker: {{ size: 6 }},
                fill: 'tozeroy',
                fillcolor: 'rgba(40, 167, 69, 0.1)'
            }},
            {{
                x: {js_timestamps},
                y: Array({len(timestamps)}).fill(80.0),
                type: 'scatter',
                mode: 'lines',
                name: 'Target (80%)',
                line: {{ color: '#007bff', width: 2, dash: 'dash' }}
            }}];

            const passRateLayout = {{
                title: 'Evaluation Pass Rate Trend (Phase 8.4)',
                yaxis: {{ title: 'Percent', range: [0, 100] }},
                showlegend: true,
                legend: {{ x: 0, y: 1.1, orientation: 'h' }},
                margin: {{ t: 30, b: 50, l: 60, r: 30 }}
            }};

            const passRateDiv = document.getElementById('passrate-chart');
            if (passRateDiv) {{
                Plotly.newPlot('passrate-chart', passRateData, passRateLayout, {{responsive: true}});
                passRateDiv.style.display = 'block';
            }}
        }}
    </script>
</body>
</html>
"""

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html_content, encoding="utf-8")


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Generate performance trends dashboard")
    parser.add_argument(
        "--history",
        type=Path,
        default=Path("output/performance_history.json"),
        help="Performance history file (default: output/performance_history.json)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("output/performance_dashboard.html"),
        help="Output HTML file (default: output/performance_dashboard.html)",
    )
    parser.add_argument(
        "--days",
        type=int,
        default=30,
        help="Number of days to display (default: 30)",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose logging",
    )

    args = parser.parse_args()

    if args.verbose:
        print(f"[INFO] History file: {args.history}")
        print(f"[INFO] Output file: {args.output}")
        print(f"[INFO] Days: {args.days}")

    # Load history
    if not args.history.exists():
        print(f"ERROR: History file not found: {args.history}", file=sys.stderr)
        print("Run verify first to generate history", file=sys.stderr)
        return 1

    history = load_performance_history(args.history, days=args.days)
    if not history:
        print(f"ERROR: No performance data in history: {args.history}", file=sys.stderr)
        return 1

    if args.verbose:
        print(f"[INFO] Loaded {len(history)} performance records")

    # Generate dashboard
    try:
        generate_performance_dashboard(history, args.output)
        print(f"Performance dashboard generated: {args.output}")
        if args.verbose:
            print(f"[INFO] Open in browser: file://{args.output.resolve()}")
        return 0
    except Exception as e:
        print(f"ERROR: Failed to generate dashboard: {e}", file=sys.stderr)
        import traceback

        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
