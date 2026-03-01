"""Inventory creation and JSON persistence."""

from __future__ import annotations

import json
import os
import socket
from pathlib import Path

from .utils import extract_dir, summarize_counter, utc_now_iso


def _risk_rank(risk: str) -> int:
    return {"low": 0, "medium": 1, "high": 2}.get(risk, 1)


def _service_kind_summary(findings: list[dict]) -> list[dict]:
    matrix: dict[tuple[str, str], dict[str, int | str]] = {}
    for row in findings:
        service = str(row.get("service_guess", "unknown"))
        kind = str(row.get("kind", "unknown"))
        key = (service, kind)
        if key not in matrix:
            matrix[key] = {
                "service_guess": service,
                "kind": kind,
                "count": 0,
                "high_risk_count": 0,
            }
        matrix[key]["count"] = int(matrix[key]["count"]) + 1
        if row.get("risk") == "high":
            matrix[key]["high_risk_count"] = int(matrix[key]["high_risk_count"]) + 1

    return sorted(matrix.values(), key=lambda x: (str(x["service_guess"]), str(x["kind"])))


def _top_dirs(findings: list[dict], top_n: int = 10) -> list[dict]:
    counts: dict[str, int] = {}
    for row in findings:
        d = extract_dir(str(row.get("file", "")))
        counts[d] = counts.get(d, 0) + 1
    top = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)[:top_n]
    return [{"directory": k, "count": v} for k, v in top]


def build_inventory(*, repo_root: str, extra_paths: list[str], findings: list[dict]) -> dict:
    total = len(findings)
    high = sum(1 for f in findings if f.get("risk") == "high")
    medium = sum(1 for f in findings if f.get("risk") == "medium")
    low = sum(1 for f in findings if f.get("risk") == "low")

    summary = {
        "total_findings": total,
        "high_risk": high,
        "medium_risk": medium,
        "low_risk": low,
        "by_service": summarize_counter(f.get("service_guess", "unknown") for f in findings),
        "by_kind": summarize_counter(f.get("kind", "unknown") for f in findings),
        "by_risk": summarize_counter(f.get("risk", "unknown") for f in findings),
        "service_kind": _service_kind_summary(findings),
        "top_directories": _top_dirs(findings, top_n=10),
        "max_risk_level": max((f.get("risk", "low") for f in findings), key=_risk_rank, default="low"),
    }

    return {
        "generated_at": utc_now_iso(),
        "host": socket.gethostname(),
        "scope": {
            "repo_root": os.path.abspath(repo_root),
            "extra_paths": [os.path.abspath(p) for p in extra_paths],
        },
        "findings": findings,
        "summary": summary,
    }


def write_inventory_json(inventory: dict, out_path: str) -> None:
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        json.dump(inventory, fh, ensure_ascii=False, indent=2)


def load_json(path: str) -> dict:
    with Path(path).open("r", encoding="utf-8") as fh:
        return json.load(fh)
