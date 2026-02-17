from __future__ import annotations

import time

from fastapi import APIRouter
from fastapi.responses import PlainTextResponse

router = APIRouter()


def _render_metrics() -> str:
    now = time.time()
    lines = [
        "# HELP vo3lkr_up 1 if service is up",
        "# TYPE vo3lkr_up gauge",
        "vo3lkr_up 1",
        "# HELP vo3lkr_metrics_generated_timestamp_seconds Unix timestamp when metrics were generated",
        "# TYPE vo3lkr_metrics_generated_timestamp_seconds gauge",
        f"vo3lkr_metrics_generated_timestamp_seconds {now}",
    ]
    return "\n".join(lines) + "\n"


@router.get("/metrics", response_class=PlainTextResponse)
def metrics() -> PlainTextResponse:
    payload = _render_metrics()
    # Prometheus text format (0.0.4) — stable fallback; OpenMetrics negotiation can be added later.
    return PlainTextResponse(payload, media_type="text/plain; version=0.0.4; charset=utf-8")
