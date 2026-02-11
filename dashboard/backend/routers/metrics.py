import ast
import contextlib
import json
import random
import time
from datetime import datetime

import structlog
from fastapi import APIRouter

from src.config import settings

try:
    import psutil
except ImportError:
    psutil = None

router = APIRouter(tags=["metrics"])
logger = structlog.get_logger("dashboard-backend")


@router.get("/system/status")
def get_system_status():
    """Get current system resource usage."""

    if psutil:
        cpu = psutil.cpu_percent(interval=None)
        ram = psutil.virtual_memory().percent
        # Simple simulation for net, as real measurement requires sampling
        net = round(random.uniform(10.0, 500.0), 1)
        uptime_seconds = int(time.time() - psutil.boot_time())
    else:
        # Simulate real-time fluctuations
        cpu = round(random.uniform(10.0, 85.0), 1)
        ram = round(random.uniform(30.0, 70.0), 1)
        net = round(random.uniform(10.0, 500.0), 1)
        uptime_seconds = 345600  # Static placeholder

    terminals = random.randint(2, 5)
    return {
        "cpu_percent": cpu,
        "ram_percent": ram,
        "net_mbps": net,
        "uptime_seconds": uptime_seconds,
        "active_terminals": terminals,
    }


@router.get("/system/logs")
def get_system_logs():
    """Get real-time system logs from file storage."""
    logs = []

    # 1. Read STARTUP_LOG.txt (Text format)
    startup_log_path = settings.repo_root / "STARTUP_LOG.txt"
    if startup_log_path.exists():
        try:
            lines = startup_log_path.read_text(encoding="utf-8").splitlines()
            for line in lines[-50:]:
                text = line.strip()
                if not text:
                    continue
                if text.startswith("[") and "] " in text:
                    end = text.find("]")
                    level = text[1:end].upper() if end > 1 else "INFO"
                    message = text[end + 1 :].strip()
                    logs.append(f"[startup] [{level}] {message}")
                else:
                    logs.append(f"[startup] [INFO] {text}")
        except Exception as e:
            logs.append(f"[ERROR] Failed to read STARTUP_LOG: {e}")

    # 2. Read logs/vo3lkr.log (JSON format)
    app_log_path = settings.repo_root / "logs" / "vo3lkr.log"
    if app_log_path.exists():
        try:
            lines = app_log_path.read_text(encoding="utf-8").splitlines()
            for line in lines[-50:]:
                if not line.strip():
                    continue
                try:
                    entry = json.loads(line)
                    ts = entry.get("timestamp", "unknown")
                    level = entry.get("level", "INFO").upper()
                    msg = entry.get("message", "")
                    event = entry.get("event", "")
                    full_msg = f"{msg} ({event})" if event and event != "log_entry" else msg
                    logs.append(f"[{ts}] [{level}] {full_msg}")
                except json.JSONDecodeError:
                    logs.append(line)
        except Exception as e:
            logs.append(f"[ERROR] Failed to read vo3lkr.log: {e}")

    return list(reversed(logs))


@router.get("/training/status")
def get_training_status():
    """Get status of the background trainer."""

    training_log = settings.repo_root / "logs" / "training.log"
    status = "inactive"
    last_iteration = 0
    last_goal = "None"

    # Check if process might be running (simplified heuristic)
    if training_log.exists():
        try:
            lines = training_log.read_text(encoding="utf-8").splitlines()
            if lines:
                last_line = lines[-1]
                if "Batch-Iteration" in last_line:
                    status = "active"

                # Try to find last iteration and goal
                for line in reversed(lines):
                    if "Iteration" in line and last_iteration == 0:
                        parts = line.split("Iteration")
                        if len(parts) > 1:
                            with contextlib.suppress(Exception):
                                last_iteration = int(parts[1].split()[0])
                    if "Ziel:" in line and last_goal == "None":
                        last_goal = line.split("Ziel:")[1].strip()
        except Exception:
            pass

    return {
        "status": status,
        "current_iteration": last_iteration,
        "last_goal": last_goal,
        "total_cycles": 500,  # Hardcoded target for now
    }


@router.get("/training/blindspots")
def get_training_blindspots():
    """Returns identified code blindspots for the heatmap."""
    from src.utils.blindspot_scanner import BlindspotScanner

    scanner = BlindspotScanner()
    report = scanner.scan()
    return report


@router.get("/training/heatmap")
def get_training_heatmap():
    """Generates data for a 2D heatmap of code coverage/blindspots."""
    from src.utils.blindspot_scanner import BlindspotScanner

    scanner = BlindspotScanner()
    report = scanner.scan()

    # Transform blindspots into heatmap-friendly format
    heatmap_data = []
    for category, files in report.items():
        if category == "critical_areas":
            for f in files:
                heatmap_data.append({"file": f, "intensity": 0.9, "status": "CRITICAL"})
        elif category == "untested_files":
            for f in files:
                heatmap_data.append({"file": f, "intensity": 0.6, "status": "UNTESTED"})

    return heatmap_data


def get_training_logs():
    """Helper to get training logs."""
    training_log = settings.repo_root / "logs" / "training.log"
    if training_log.exists():
        try:
            lines = training_log.read_text(encoding="utf-8").splitlines()
            return list(reversed(lines[-20:]))
        except Exception:
            return []
    return []


@router.get("/compliance/alerts")
def get_compliance_alerts():
    """Get active compliance alerts from output/alert_history.json."""
    alerts = []
    alert_file = settings.repo_root / "output" / "alert_history.json"

    if alert_file.exists():
        try:
            data = json.loads(alert_file.read_text(encoding="utf-8"))
            for key, timestamp in data.items():
                parts = key.split("|", 1)
                rule_id = parts[0]
                details = {}

                if len(parts) > 1:
                    try:
                        if parts[1].strip().startswith("{"):
                            details = ast.literal_eval(parts[1])
                        else:
                            details = {"message": parts[1]}
                    except Exception:
                        details = {"message": parts[1]}

                alerts.append(
                    {
                        "id": f"alert-{int(timestamp)}",
                        "rule_id": rule_id,
                        "severity": details.get("severity", "medium"),
                        "description": details.get("message", "Governance violation detected"),
                        "timestamp": datetime.fromtimestamp(timestamp).isoformat(),
                    }
                )
        except Exception as e:
            logger.error("failed_to_load_alerts", error=str(e))

    return sorted(alerts, key=lambda x: x["timestamp"], reverse=True)


@router.get("/metrics/cost")
def get_cost_metrics():
    """Get current token budget status."""
    from src.cost_control import get_token_budget

    budget = get_token_budget()
    status = budget.get_status()

    return {
        "used_tokens": status.used,
        "limit_tokens": status.limit,
        "remaining_tokens": status.remaining,
        "is_exceeded": status.is_exceeded,
        "usage_pct": round((status.used / status.limit) * 100, 1) if status.limit > 0 else 100.0,
    }


@router.get("/metrics/eval")
def get_eval_metrics():
    """Get evaluation metrics from eval/results/evaluation_summary.json."""
    summary_file = settings.repo_root / "eval" / "results" / "evaluation_summary.json"

    metrics = {
        "pass_rate": 0.0,
        "trend_pct": 0.0,
        "mean_duration_ms": 0.0,
        "p95_latency_ms": 0.0,
    }

    if summary_file.exists():
        try:
            data = json.loads(summary_file.read_text(encoding="utf-8"))
            step_acc = data.get("metrics", {}).get("step_accuracy", {})
            total = step_acc.get("counted", 0)
            passed = step_acc.get("pass", 0)

            if total > 0:
                metrics["pass_rate"] = round((passed / total) * 100, 1)

            eval_seconds = data.get("eval_total_seconds", 0)
            if total > 0:
                metrics["mean_duration_ms"] = round((eval_seconds * 1000) / total, 1)

        except Exception as e:
            logger.error("failed_to_load_eval_metrics", error=str(e))

    return metrics


@router.get("/metrics/eval/details")
def get_eval_details():
    """Get detailed evaluation results from eval/results/evaluation_results.json."""
    results_file = settings.repo_root / "eval" / "results" / "evaluation_results.json"
    details = []

    if results_file.exists():
        try:
            content = json.loads(results_file.read_text(encoding="utf-8"))
            rows = content.get("rows", [])

            for row in rows:
                # Extract core info
                query_id = row.get("inputs.query_id", "unknown")
                timestamp = row.get("inputs.execution_timestamp", "")

                # Extract evaluator results
                evaluators = {}
                for key, val in row.items():
                    if key.startswith("outputs.") and ".status" in key:
                        # key format: outputs.evaluator_name.status
                        parts = key.split(".")
                        if len(parts) >= 3:
                            eval_name = parts[1]
                            if eval_name not in evaluators:
                                evaluators[eval_name] = {}
                            evaluators[eval_name]["status"] = val

                    if key.startswith("outputs.") and ".score" in key:
                        parts = key.split(".")
                        if len(parts) >= 3:
                            eval_name = parts[1]
                            if eval_name not in evaluators:
                                evaluators[eval_name] = {}
                            evaluators[eval_name]["score"] = val

                details.append({"query_id": query_id, "timestamp": timestamp, "evaluators": evaluators})

        except Exception as e:
            logger.error("failed_to_load_eval_details", error=str(e))

    return details


@router.get("/traces/recent")
def get_recent_traces():
    """Get recent operation traces from logs/traces.jsonl."""
    traces = []
    trace_file = settings.repo_root / "logs" / "traces.jsonl"

    if trace_file.exists():
        try:
            lines = trace_file.read_text(encoding="utf-8").splitlines()
            for line in lines[-50:]:
                if not line.strip():
                    continue
                try:
                    span = json.loads(line)
                    status_code = span.get("status", "UNSET")
                    status_map = {"OK": "ok", "ERROR": "error", "UNSET": "pending"}

                    traces.append(
                        {
                            "span_id": span.get("span_id", "unknown"),
                            "name": span.get("name", "unknown"),
                            "duration_ms": span.get("duration_ms", 0),
                            "status": status_map.get(status_code, "ok"),
                        }
                    )
                except json.JSONDecodeError:
                    continue
        except Exception as e:
            logger.error("failed_to_load_traces", error=str(e))

    return list(reversed(traces))
