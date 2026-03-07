"""Vo3lk3r Meta-Governor Runner (minimal reference implementation)

Purpose:
- Read an intake.json
- Apply config rules
- Produce classification.json, routing.json, gate.json, risk_matrix.md, run_report.md
- Append audit events to audit.jsonl

This is intentionally dependency-light and designed to be dropped into an existing codebase.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any


def _utc_ts() -> str:
    return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_yaml_like(path: Path) -> dict[str, Any]:
    """Ultra-minimal YAML reader for this template pack.

    NOTE: Replace with proper YAML parser (PyYAML/ruamel) in production.
    This supports only 'key: value' and simple nesting via indentation.
    """
    data: dict[str, Any] = {}
    stack: list[tuple[int, dict[str, Any]]] = [(0, data)]
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.rstrip()
        if not line or line.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        if ":" not in line:
            continue
        key, val = line.lstrip().split(":", 1)
        key = key.strip()
        val = val.strip().strip('"')
        # find parent
        while stack and indent < stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]
        if val == "":
            parent[key] = {}
            stack.append((indent + 2, parent[key]))
        else:
            # booleans/ints
            if val.lower() in ("true", "false"):
                parent[key] = val.lower() == "true"
            elif val.startswith("[") and val.endswith("]"):
                inner = val[1:-1].strip()
                if not inner:
                    parent[key] = []
                else:
                    parent[key] = [
                        item.strip().strip('"\'')
                        for item in inner.split(",")
                        if item.strip()
                    ]
            else:
                try:
                    parent[key] = int(val)
                except ValueError:
                    parent[key] = val
    return data


def compute_risk(intake: dict[str, Any], category: str) -> dict[str, int]:
    """Heuristic risk scoring (replace with your own rules)."""
    flags = intake.get("flags", {}) or {}
    risk = {"legal": 0, "financial": 0, "public": 0, "security": 0, "operational": 0}

    if category in ("BEHOERDEN", "RECHT"):
        risk["legal"] = 8
    if flags.get("money"):
        risk["financial"] = max(risk["financial"], 7)
    if flags.get("publish"):
        risk["public"] = max(risk["public"], 6)
    if flags.get("legal_document") or flags.get("deadline_present"):
        risk["legal"] = max(risk["legal"], 7)

    # mild default
    for k in risk:
        risk[k] = min(10, max(0, int(risk[k])))
    return risk


def classify(intake: dict[str, Any]) -> dict[str, Any]:
    text = (intake.get("request", "") + " " + (intake.get("context", "") or "")).lower()

    category = "GENERAL"
    labels: list[str] = []
    confidence = 0.72
    signals: list[str] = []

    if any(k in text for k in ["jobcenter", "anhörung", "widerspruch", "bescheid", "frist", "kdu", "eks"]):
        category = "BEHOERDEN"
        labels += ["deadline_sensitive", "official_communication"]
        confidence = 0.86
        signals += ["keyword_match:jobcenter/bescheid/frist"]
    elif any(k in text for k in ["rechnung", "steuer", "vertrag", "kredit", "konto"]):
        category = "FINANZEN"
        labels += ["money_related"]
        confidence = 0.80
        signals += ["keyword_match:finance"]
    elif any(k in text for k in ["deploy", "github", "ci", "workflow", "secret", "docker"]):
        category = "TECH"
        labels += ["ops_change"]
        confidence = 0.78
        signals += ["keyword_match:devops"]

    rationale = f"Category='{category}' based on keyword signals and flags."
    return {
        "case_id": intake["case_id"],
        "category": category,
        "subtype": "",
        "labels": labels,
        "confidence": float(confidence),
        "rationale": rationale,
        "signals": signals,
    }


def route(category: str, config: dict[str, Any], gate_required: bool) -> dict[str, Any]:
    routing_map = ((config.get("routing") or {}).get("map")) or {}
    fallback = ((config.get("routing") or {}).get("fallback")) or ["GENERALIST"]
    agents = routing_map.get(category, fallback)

    tasks = []
    for i, a in enumerate(agents, start=1):
        tasks.append(
            {
                "task_id": f"T{i:03d}",
                "agent": a,
                "objective": f"Handle category '{category}' end-to-end with required outputs.",
                "inputs": ["intake.json", "assets/*"],
                "expected_outputs": ["draft_output", "evidence_list", "notes"],
                "gate_required": bool(gate_required),
            }
        )

    return {
        "primary_agents": agents,
        "tasks": tasks,
        "rationale": "Agents selected by routing.map with fallback.",
    }


def should_gate(
    category: str, confidence: float, risk: dict[str, int], intake: dict[str, Any], config: dict[str, Any]
) -> tuple[bool, list[str], list[str]]:
    reasons: list[str] = []
    open_q: list[str] = []

    gates = config.get("gates") or {}
    hard_categories = set(gates.get("hard_categories") or [])
    thresholds = gates.get("thresholds") or {}

    flags = intake.get("flags", {}) or {}

    gate = False
    if category in hard_categories:
        gate = True
        reasons.append(f"Hard category rule: {category}")

    if confidence < 0.70:
        gate = True
        reasons.append("Low confidence (<0.70)")

    for dim, thr in thresholds.items():
        try:
            if risk.get(dim, 0) >= int(thr):
                gate = True
                reasons.append(f"Risk threshold hit: {dim}={risk.get(dim)} >= {thr}")
        except Exception:
            pass

    # cheap missing-info detection
    if not intake.get("assets"):
        open_q.append("No assets attached. Which files/screenshots belong to this case?")
    if category == "BEHOERDEN" and not flags.get("deadline_present"):
        open_q.append("Is there a deadline on the document? If yes: exact date + where stated.")

    if open_q and not gate:
        # soft gate if open questions exist
        gate = True
        reasons.append("Open questions present (missing information).")

    return gate, reasons[:8], open_q[:8]


def write_md_risk_matrix(case_id: str, category: str, risk: dict[str, int], reasons: list[str]) -> str:
    lines = [
        f"# Risk Matrix — {case_id}",
        "",
        f"- Category: **{category}**",
        "",
        "## Scores (0–10)",
        "",
        "| Dimension | Score |",
        "|---|---:|",
    ]
    for k in ["legal", "financial", "public", "security", "operational"]:
        lines.append(f"| {k} | {risk.get(k,0)} |")
    lines += ["", "## Reasons", ""]
    for r in reasons:
        lines.append(f"- {r}")
    lines.append("")
    return "\n".join(lines)


def append_audit(audit_path: Path, event: dict[str, Any]) -> None:
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    with audit_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")


def run(intake_path: Path, out_dir: Path, config_path: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    config = load_yaml_like(config_path)
    intake = json.loads(intake_path.read_text(encoding="utf-8"))

    cls = classify(intake)
    risk = compute_risk(intake, cls["category"])
    gate, reasons, open_q = should_gate(cls["category"], cls["confidence"], risk, intake, config)

    routing = route(cls["category"], config, gate_required=gate)
    routing["case_id"] = intake["case_id"]

    gate_obj = {
        "case_id": intake["case_id"],
        "gate": bool(gate),
        "risk": risk,
        "reasons": reasons,
        "open_questions": open_q,
    }

    (out_dir / "classification.json").write_text(json.dumps(cls, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "routing.json").write_text(json.dumps(routing, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "gate.json").write_text(json.dumps(gate_obj, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "risk_matrix.md").write_text(
        write_md_risk_matrix(intake["case_id"], cls["category"], risk, reasons), encoding="utf-8"
    )

    run_report = [
        f"# Run Report — {intake['case_id']}",
        "",
        f"- Timestamp: {_utc_ts()}",
        f"- Category: {cls['category']} (confidence={cls['confidence']:.2f})",
        f"- Gate: {'TRUE' if gate else 'FALSE'}",
        "",
        "## Routing",
        "",
        f"- Primary agents: {', '.join(routing['primary_agents'])}",
        f"- Tasks: {len(routing['tasks'])}",
        "",
        "## Open Questions",
        "",
    ]
    if open_q:
        run_report += [f"- {q}" for q in open_q]
    else:
        run_report += ["- None"]
    run_report.append("")
    (out_dir / "run_report.md").write_text("\n".join(run_report), encoding="utf-8")

    audit_path = out_dir / "audit.jsonl"
    append_audit(
        audit_path,
        {
            "ts": _utc_ts(),
            "case_id": intake["case_id"],
            "event_type": "classification",
            "actor": "META_GOVERNOR",
            "summary": f"Classified as {cls['category']} (conf={cls['confidence']:.2f})",
            "data": cls,
        },
    )
    append_audit(
        audit_path,
        {
            "ts": _utc_ts(),
            "case_id": intake["case_id"],
            "event_type": "gate_decision",
            "actor": "META_GOVERNOR",
            "summary": f"Gate={'TRUE' if gate else 'FALSE'}",
            "data": gate_obj,
        },
    )
    append_audit(
        audit_path,
        {
            "ts": _utc_ts(),
            "case_id": intake["case_id"],
            "event_type": "routing",
            "actor": "META_GOVERNOR",
            "summary": f"Routed to {routing['primary_agents']}",
            "data": routing,
        },
    )


def demo(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    cfg = out_dir / "meta_governor_config.yaml"
    if not cfg.exists():
        raise FileNotFoundError("meta_governor_config.yaml must exist next to demo output dir")

    cases = [
        {
            "case_id": "2026-01-07__BEHOERDEN__Jobcenter__Anhoerung-Meldeversaeumnis__v1",
            "request": "Jobcenter Anhörung Meldeversäumnis beantworten, Frist beachten, Schreiben erstellen.",
            "context": "Ich brauche ein druckfertiges Schreiben + Anlagenliste. Bitte Gate setzen.",
            "flags": {"deadline_present": True, "legal_document": True, "publish": False, "money": False},
            "assets": [],
        },
        {
            "case_id": "2026-01-07__TECH__GitHub__Workflows__v1",
            "request": "GitHub Actions laufen seit Tagen nicht. Vollständigen Testlauf beim Laptop-Start.",
            "context": "Windows + PowerShell. Diagnose + Fix-Plan.",
            "flags": {"publish": False, "money": False},
            "assets": [],
        },
        {
            "case_id": "2026-01-07__CONTENT__TikTok__Affiliate__v1",
            "request": "Erstelle 5 TikTok Skripte für Affiliate-Produkte mit Call-to-Action.",
            "context": "Keine heiklen Themen. Nur Content.",
            "flags": {"publish": True, "money": True},
            "assets": [],
        },
    ]

    for c in cases:
        intake = {
            "case_id": c["case_id"],
            "timestamp": _utc_ts(),
            "request": c["request"],
            "context": c["context"],
            "assets": c["assets"],
            "flags": c["flags"],
        }
        case_dir = out_dir / "demo_runs" / c["case_id"]
        case_dir.mkdir(parents=True, exist_ok=True)
        intake_path = case_dir / "intake.json"
        intake_path.write_text(json.dumps(intake, ensure_ascii=False, indent=2), encoding="utf-8")
        run(intake_path=intake_path, out_dir=case_dir, config_path=cfg)


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--intake", type=str, help="Path to intake.json")
    p.add_argument("--out", type=str, required=True, help="Output directory")
    p.add_argument("--config", type=str, required=True, help="Config yaml")
    p.add_argument("--demo", action="store_true", help="Run demo cases")
    args = p.parse_args()

    out_dir = Path(args.out)
    if args.demo:
        demo(out_dir)
    else:
        if not args.intake:
            raise SystemExit("--intake required unless --demo")
        run(Path(args.intake), out_dir, Path(args.config))
