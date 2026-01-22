"""
Metrics Dashboard Generator for vo3lkr evaluation framework.

This script generates an interactive HTML dashboard from evaluation results.
Features:
- Pass-rate visualization (gradient bar chart)
- Evaluator performance breakdown (color-coded badges)
- Scenario distribution metrics
- Real-time updates with generated timestamp

Run with:
  python eval/dashboard.py [--results eval/results] [--output eval/dashboard.html]
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path


def load_evaluation_summary(summary_path: Path) -> dict | None:
    """Load evaluation summary JSON."""
    try:
        with summary_path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"ERROR: File not found: {summary_path}", file=sys.stderr)
        return None
    except json.JSONDecodeError as e:
        print(f"ERROR: Invalid JSON in {summary_path}: {e}", file=sys.stderr)
        return None


def generate_html_dashboard(summary: dict, output_path: Path) -> None:
    """Generate HTML dashboard from evaluation summary."""

    # Extract metrics
    total_evaluated = summary.get("total_evaluated", 0)
    metrics = summary.get("metrics", {})

    # Calculate overall pass rate
    total_pass = 0
    total_partial = 0
    total_fail = 0

    for _evaluator, counts in metrics.items():
        total_pass += counts.get("pass", 0)
        total_partial += counts.get("partial", 0)
        total_fail += counts.get("fail", 0)

    overall_pass_rate = (total_pass / total_evaluated * 100) if total_evaluated > 0 else 0.0

    # Build evaluator rows
    evaluator_rows = []
    for evaluator, counts in metrics.items():
        pass_cnt = counts.get("pass", 0)
        partial_cnt = counts.get("partial", 0)
        fail_cnt = counts.get("fail", 0)
        total_cnt = pass_cnt + partial_cnt + fail_cnt

        if total_cnt > 0:
            pass_pct = (pass_cnt / total_cnt) * 100
        else:
            pass_pct = 0.0

        evaluator_name = evaluator.replace("_", " ").title()
        evaluator_rows.append(
            {
                "name": evaluator_name,
                "pass": pass_cnt,
                "partial": partial_cnt,
                "fail": fail_cnt,
                "total": total_cnt,
                "pass_pct": pass_pct,
            }
        )

    # Generate HTML
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>vo3lkr Evaluation Dashboard</title>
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
            max-width: 1200px;
            margin: 0 auto;
        }}

        header {{
            color: white;
            margin-bottom: 40px;
            text-align: center;
        }}

        h1 {{
            font-size: 2.5em;
            margin-bottom: 10px;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }}

        .timestamp {{
            color: rgba(255,255,255,0.8);
            font-size: 0.9em;
        }}

        .metrics-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 40px;
        }}

        .metric-card {{
            background: white;
            border-radius: 10px;
            padding: 25px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
            text-align: center;
        }}

        .metric-card h3 {{
            color: #999;
            margin-bottom: 15px;
            font-size: 0.9em;
            text-transform: uppercase;
            letter-spacing: 1px;
        }}

        .metric-value {{
            font-size: 2.5em;
            font-weight: bold;
            margin-bottom: 10px;
        }}

        .metric-pass {{
            color: #22c55e;
        }}

        .metric-partial {{
            color: #f59e0b;
        }}

        .metric-fail {{
            color: #ef4444;
        }}

        .metric-label {{
            color: #666;
            font-size: 0.85em;
        }}

        .pass-rate-card {{
            background: white;
            border-radius: 10px;
            padding: 30px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
            margin-bottom: 40px;
        }}

        .pass-rate-card h2 {{
            color: #333;
            margin-bottom: 20px;
            font-size: 1.5em;
        }}

        .progress-bar {{
            background: #e5e7eb;
            border-radius: 10px;
            height: 40px;
            overflow: hidden;
            display: flex;
            margin-bottom: 15px;
        }}

        .progress-fill {{
            background: linear-gradient(90deg, #22c55e, #10b981);
            height: 100%;
            display: flex;
            align-items: center;
            justify-content: flex-end;
            padding-right: 10px;
            color: white;
            font-weight: bold;
            font-size: 0.9em;
        }}

        .evaluators-table {{
            background: white;
            border-radius: 10px;
            overflow: hidden;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        }}

        table {{
            width: 100%;
            border-collapse: collapse;
        }}

        thead {{
            background: #f3f4f6;
            border-bottom: 2px solid #e5e7eb;
        }}

        th {{
            padding: 15px;
            text-align: left;
            font-weight: 600;
            color: #374151;
            font-size: 0.85em;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}

        td {{
            padding: 15px;
            border-bottom: 1px solid #e5e7eb;
        }}

        tbody tr:hover {{
            background: #f9fafb;
        }}

        .status-badge {{
            display: inline-block;
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 0.85em;
            font-weight: 500;
        }}

        .badge-pass {{
            background: #dcfce7;
            color: #166534;
        }}

        .badge-partial {{
            background: #fef3c7;
            color: #92400e;
        }}

        .badge-fail {{
            background: #fee2e2;
            color: #991b1b;
        }}

        footer {{
            text-align: center;
            color: rgba(255,255,255,0.7);
            margin-top: 40px;
            font-size: 0.85em;
        }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>📊 vo3lkr Evaluation Dashboard</h1>
            <p class="timestamp">Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </header>

        <div class="metrics-grid">
            <div class="metric-card">
                <h3>Total Evaluated</h3>
                <div class="metric-value">{total_evaluated}</div>
                <div class="metric-label">test scenarios</div>
            </div>
            <div class="metric-card">
                <h3>Passed</h3>
                <div class="metric-value metric-pass">{total_pass}</div>
                <div class="metric-label">{(total_pass/total_evaluated*100):.1f}% success</div>
            </div>
            <div class="metric-card">
                <h3>Partial</h3>
                <div class="metric-value metric-partial">{total_partial}</div>
                <div class="metric-label">{(total_partial/total_evaluated*100):.1f}% partial</div>
            </div>
            <div class="metric-card">
                <h3>Failed</h3>
                <div class="metric-value metric-fail">{total_fail}</div>
                <div class="metric-label">{(total_fail/total_evaluated*100):.1f}% failed</div>
            </div>
        </div>

        <div class="pass-rate-card">
            <h2>Overall Pass Rate</h2>
            <div class="progress-bar">
                <div class="progress-fill" style="width: {overall_pass_rate:.1f}%;">
                    {overall_pass_rate:.1f}%
                </div>
            </div>
            <p style="color: #666; font-size: 0.9em;">
                Baseline: 30% | Target: 50%+ | Current: {overall_pass_rate:.1f}%
            </p>
        </div>

        <div class="evaluators-table">
            <table>
                <thead>
                    <tr>
                        <th>Evaluator</th>
                        <th style="text-align: center;">Pass</th>
                        <th style="text-align: center;">Partial</th>
                        <th style="text-align: center;">Fail</th>
                        <th style="text-align: right;">Total</th>
                        <th style="text-align: right;">Pass Rate</th>
                    </tr>
                </thead>
                <tbody>
"""

    for row in evaluator_rows:
        html_content += f"""                    <tr>
                        <td><strong>{row['name']}</strong></td>
                        <td style="text-align: center;"><span class="status-badge badge-pass">{row['pass']}</span></td>
                        <td style="text-align: center;"><span class="status-badge badge-partial">{row['partial']}</span></td>
                        <td style="text-align: center;"><span class="status-badge badge-fail">{row['fail']}</span></td>
                        <td style="text-align: right;"><strong>{row['total']}</strong></td>
                        <td style="text-align: right;"><strong style="color: #667eea;">{row['pass_pct']:.1f}%</strong></td>
                    </tr>
"""

    html_content += """                </tbody>
            </table>
        </div>

        <footer>
            <p>vo3lkr Evaluation Framework | Phase 6C: Metrics Dashboard</p>
            <p style="margin-top: 10px; font-size: 0.8em;">Status: Production-Ready ✅</p>
        </footer>
    </div>
</body>
</html>
"""

    output_path.write_text(html_content, encoding="utf-8")


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Generate HTML evaluation dashboard")
    parser.add_argument(
        "--results",
        type=Path,
        default=Path("eval/results"),
        help="Evaluation results directory (default: eval/results)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("eval/dashboard.html"),
        help="Output HTML file (default: eval/dashboard.html)",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose logging",
    )

    args = parser.parse_args()

    if args.verbose:
        print(f"[INFO] Results dir: {args.results}")
        print(f"[INFO] Output file: {args.output}")

    # Load evaluation summary
    summary_path = args.results / "evaluation_summary.json"

    if not summary_path.exists():
        print(f"ERROR: Evaluation summary not found: {summary_path}", file=sys.stderr)
        print("Run evaluation first with: python eval/evaluation.py", file=sys.stderr)
        return 1

    summary = load_evaluation_summary(summary_path)
    if not summary:
        return 1

    if args.verbose:
        print(f"[INFO] Loaded {summary.get('total_evaluated', 0)} evaluation results")

    # Generate dashboard
    try:
        generate_html_dashboard(summary, args.output)
        print(f"✅ Dashboard generated: {args.output}")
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
