from pathlib import Path

path = Path("src/agent_orchestrator.py")
text = path.read_text()
if "from functools import wraps" not in text:
    text = text.replace("import time\n", "import time\nfrom functools import wraps\n", 1)
if "from prometheus_client import Counter" not in text:
    text = text.replace(
        "from dependency_injector.wiring import Provide, inject\n\n",
        "from dependency_injector.wiring import Provide, inject\nfrom prometheus_client import Counter, Gauge, Histogram, start_http_server\n\n",
        1,
    )
old_block = "logger = get_logger(__name__)\n\n_shutdown_hook_registered = False"
new_block = "\n".join(
    [
        "logger = get_logger(__name__)",
        "",
        "_METRICS_SERVER_STARTED = False",
        "_ORCHESTRATOR_METRICS_PORT = int(os.getenv( VO3LK3R_ORCHESTRATOR_METRICS_PORT, 8502))",
        "",
        "_WORKFLOWS_STARTED = Counter(",
        "    vo3lkr_orchestrator_workflow_runs_started_total,",
        "    Count of orchestrator workflows that have been scheduled,",
        ")",
        "_WORKFLOW_OUTCOME = Counter(",
        "    vo3lkr_orchestrator_workflow_runs_total,",
        "    Count of orchestrator workflows by outcome,",
        "    [status],",
        ")",
        "_ACTIVE_WORKFLOWS = Gauge(",
        "    vo3lkr_orchestrator_active_workflows,",
        "    Number of workflows currently executing,",
        ")",
        "_WORKFLOW_DURATION = Histogram(",
        "    vo3lkr_orchestrator_workflow_duration_seconds,",
        "    Duration of orchestrator workflow executions,",
        ")",
        "",
        "def _start_orchestrator_metrics_server(port: int | None = None) -> None:",
        '    "Start the Prometheus HTTP metrics endpoint."',
        "    global _METRICS_SERVER_STARTED",
        "    if _METRICS_SERVER_STARTED:",
        "        return",
        "",
        "    target_port = port or _ORCHESTRATOR_METRICS_PORT",
        "    try:",
        "        start_http_server(target_port)",
        "        _METRICS_SERVER_STARTED = True",
        "        logger.info(Started orchestrator metrics server, port=target_port)",
        "    except OSError as exc:",
        "        logger.warning(",
        "            Failed to start orchestrator metrics server,",
        "            error=str(exc),",
        "            port=target_port,",
        "        )",
        "",
        "def _instrument_run_workflow(func):",
        '    "Decorator that emits Prometheus metrics for workflow executions."',
        "",
        "    @wraps(func)",
        "    async def wrapper(self, *args, **kwargs):",
        "        _start_orchestrator_metrics_server()",
        "        _WORKFLOWS_STARTED.inc()",
        "        _ACTIVE_WORKFLOWS.inc()",
        "        start_time = time.monotonic()",
        "        try:",
        "            result = await func(self, *args, **kwargs)",
        "            status_label = success if result.success else failure",
        "            _WORKFLOW_OUTCOME.labels(status=status_label).inc()",
        "            return result",
        "        except Exception:",
        "            _WORKFLOW_OUTCOME.labels(status=error).inc()",
        "            raise",
        "        finally:",
        "            duration = time.monotonic() - start_time",
        "            _WORKFLOW_DURATION.observe(duration)",
        "            _ACTIVE_WORKFLOWS.dec()",
        "",
        "    return wrapper",
        "",
        "_shutdown_hook_registered = False",
    ]
)
if old_block not in text:
    raise SystemExit("logger block missing")
text = text.replace(old_block, new_block, 1)
marker = "async def run_workflow("
if marker not in text:
    raise SystemExit("run_workflow marker missing")
text = text.replace(marker, "@_instrument_run_workflow\n" + marker, 1)
path.write_text(text)
