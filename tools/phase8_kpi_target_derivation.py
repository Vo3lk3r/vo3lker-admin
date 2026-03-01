#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _round3(value: float) -> float:
    return round(value, 3)


def _derive_kpi(item: dict[str, Any]) -> dict[str, Any]:
    name = str(item.get("name", "")).strip()
    out = {"name": name, "derived_from_phase7": True}

    if name in {"reliability_success_rate", "gate_stability_pass_rate"}:
        base_target = float(item.get("target", 0.0))
        uplift = 0.005 if name == "reliability_success_rate" else 0.01
        cap = 0.997 if name == "reliability_success_rate" else 0.995
        new_target = min(base_target + uplift, cap)
        out["target"] = _round3(new_target)
        out["warning_below"] = _round3(new_target - 0.007)
        out["critical_below"] = _round3(new_target - 0.018)
        return out

    if name == "throughput_daily_verifies":
        base_target = float(item.get("target", 0.0))
        new_target = int(round(base_target * 1.08))
        out["target"] = new_target
        out["warning_below"] = max(new_target - 4, 1)
        out["critical_below"] = max(new_target - 8, 1)
        return out

    if name == "mttr_minutes":
        base_target = float(item.get("target_max", 30))
        new_target = max(int(round(base_target * 0.9)), 18)
        out["target_max"] = new_target
        out["warning_above"] = new_target + 3
        out["critical_above"] = new_target + 10
        return out

    for k, v in item.items():
        if k != "name":
            out[k] = v
    return out


def derive_targets(phase7_snapshot: dict[str, Any]) -> dict[str, Any]:
    derived_kpis = [_derive_kpi(kpi) for kpi in phase7_snapshot.get("kpis", [])]
    return {
        "generated_at_utc": _utc_now(),
        "framework_version": "phase8_kpi_v1",
        "derived_from": {
            "framework_version": phase7_snapshot.get("framework_version"),
            "source_status": phase7_snapshot.get("status"),
        },
        "status": "proposed",
        "kpis": derived_kpis,
    }


def _render_md(snapshot: dict[str, Any]) -> str:
    lines = [
        "# Phase8 KPI Targets Snapshot",
        "",
        f"- Generated (UTC): `{snapshot['generated_at_utc']}`",
        f"- Framework Version: `{snapshot['framework_version']}`",
        f"- Derived From: `{snapshot['derived_from'].get('framework_version')}`",
        f"- Status: `{snapshot['status']}`",
        "",
        "| KPI | Target | Warning | Critical |",
        "|---|---|---|---|",
    ]
    for k in snapshot.get("kpis", []):
        if "target" in k:
            lines.append(
                f"| {k['name']} | >= {k['target']} | < {k.get('warning_below')} | < {k.get('critical_below')} |"
            )
        else:
            lines.append(
                f"| {k['name']} | <= {k.get('target_max')} | > {k.get('warning_above')} | > {k.get('critical_above')} |"
            )
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Derive Phase8 KPI targets from Phase7 KPI baseline snapshot.")
    p.add_argument("--phase7-snapshot", default="docs/runbooks/PHASE7_KPI_TARGETS_SNAPSHOT_2026-03-01.json")
    p.add_argument("--out-json", default="docs/runbooks/PHASE8_KPI_TARGETS_SNAPSHOT_2026-03-01.json")
    p.add_argument("--out-md", default="docs/runbooks/PHASE8_KPI_TARGETS_SNAPSHOT_2026-03-01.md")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    phase7 = _read_json(Path(args.phase7_snapshot))
    snapshot = derive_targets(phase7)
    out_json = Path(args.out_json)
    out_md = Path(args.out_md)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out_md.write_text(_render_md(snapshot), encoding="utf-8")
    print(
        json.dumps(
            {
                "framework_version": snapshot["framework_version"],
                "kpi_count": len(snapshot.get("kpis", [])),
                "out_json": str(out_json),
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
