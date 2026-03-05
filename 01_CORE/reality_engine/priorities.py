from __future__ import annotations

import datetime as dt
from typing import Any


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")


class PriorityEngine:
    """Ranks actions by impact, effort, and risk using a simple weighted score."""

    def rank(self, recommendations: list[dict[str, Any]]) -> list[dict[str, Any]]:
        ranked: list[dict[str, Any]] = []
        for row in recommendations:
            if not isinstance(row, dict):
                continue
            impact = int(row.get("impact", 0))
            effort = int(row.get("effort", 0))
            risk = int(row.get("risk", 0))
            score = (impact * 3) - (effort * 1) - (risk * 2)
            enriched = dict(row)
            enriched["priority_score"] = score
            enriched["created_at"] = _now()
            ranked.append(enriched)
        ranked.sort(key=lambda r: int(r["priority_score"]), reverse=True)
        for idx, row in enumerate(ranked, start=1):
            row["priority_rank"] = idx
        return ranked
