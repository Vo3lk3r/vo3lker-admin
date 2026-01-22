from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any


def _root() -> Path:
    root = os.getenv("VO3LK3R_REPO_ROOT", os.getenv("VO3LK3R_HOME", "")).strip()
    if not root:
        raise RuntimeError("VO3LK3R_REPO_ROOT not set. Point it to your Vo3lk3r repo root.")
    return Path(root).expanduser().resolve()


def _out_dir() -> Path:
    out = os.getenv("VO3LKR_MCP_OUT", "_mcp_out").strip()
    p = Path(out)
    if not p.is_absolute():
        p = _root() / p
    return p.resolve()


def _allow_writes() -> bool:
    return os.getenv("VO3LKR_ALLOW_WRITES", "0").strip() == "1"


def _utc_ts() -> str:
    return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"


def _safe_resolve(rel: str) -> Path:
    root = _root()
    p = (root / rel).resolve()
    if root not in p.parents and p != root:
        raise ValueError(f"Path escapes VO3LKR_ROOT: {rel}")
    if not p.exists() or not p.is_file():
        raise FileNotFoundError(f"File not found: {rel}")
    return p


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def build_intake(
    request: str,
    context: str,
    flags: dict[str, Any],
    asset_paths: list[str],
    case_id: str | None = None,
) -> dict[str, Any]:
    if not case_id:
        case_id = datetime.utcnow().strftime("%Y-%m-%d__CASE__%H%M%S")
    assets = []
    for rel in asset_paths:
        p = _safe_resolve(rel)
        assets.append(
            {
                "path": rel,
                "abs_path": str(p),
                "sha256": _sha256_file(p),
            }
        )
    return {
        "case_id": case_id,
        "timestamp": _utc_ts(),
        "request": request,
        "context": context,
        "flags": flags or {},
        "assets": assets,
    }


def classify_only(intake: dict[str, Any]) -> dict[str, Any]:
    text = (intake.get("request", "") + " " + (intake.get("context", "") or "")).lower()
    flags = intake.get("flags", {}) or {}
    category = "GENERAL"
    confidence = 0.72
    labels: list[str] = []
    signals: list[str] = []

    if any(k in text for k in ["jobcenter", "anhörung", "widerspruch", "bescheid", "frist", "kdu", "eks"]):
        category = "BEHOERDEN"
        confidence = 0.86
        labels += ["deadline_sensitive", "official_communication"]
        signals += ["keyword_match:jobcenter/bescheid/frist"]
    elif any(k in text for k in ["rechnung", "steuer", "vertrag", "kredit", "konto"]):
        category = "FINANZEN"
        confidence = 0.80
        labels += ["money_related"]
        signals += ["keyword_match:finance"]
    elif any(k in text for k in ["deploy", "github", "ci", "workflow", "secret", "docker"]):
        category = "TECH"
        confidence = 0.78
        labels += ["ops_change"]
        signals += ["keyword_match:devops"]

    if flags.get("legal_document") or flags.get("deadline_present"):
        labels.append("legal_or_deadline_flag")

    return {
        "case_id": intake["case_id"],
        "category": category,
        "confidence": float(confidence),
        "labels": labels,
        "signals": signals,
        "rationale": f"Category='{category}' based on keyword signals + flags.",
    }


def _compute_risk(intake: dict[str, Any], category: str) -> dict[str, int]:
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
    return {k: int(max(0, min(10, v))) for k, v in risk.items()}


def gate_only(intake: dict[str, Any]) -> dict[str, Any]:
    cls = classify_only(intake)
    category = cls["category"]
    confidence = cls["confidence"]
    risk = _compute_risk(intake, category)

    gate = False
    reasons: list[str] = []
    open_q: list[str] = []

    if category in ("BEHOERDEN", "RECHT"):
        gate = True
        reasons.append(f"Hard category rule: {category}")

    if confidence < 0.70:
        gate = True
        reasons.append("Low confidence (<0.70)")

    for dim in ["legal", "financial", "public", "security", "operational"]:
        if risk.get(dim, 0) >= 7:
            gate = True
            reasons.append(f"Risk threshold hit: {dim}={risk.get(dim)} >= 7")

    flags = intake.get("flags", {}) or {}
    if category == "BEHOERDEN" and not flags.get("deadline_present"):
        open_q.append("Ist eine Frist im Dokument genannt? Wenn ja: genaues Datum + Stelle im Dokument.")
    if not intake.get("assets"):
        open_q.append("Es sind keine Dateien angegeben. Welche Datei(en) gehören zu diesem Fall?")

    if open_q and not gate:
        gate = True
        reasons.append("Open questions present (missing information).")

    return {
        "case_id": intake["case_id"],
        "gate": bool(gate),
        "risk": risk,
        "reasons": reasons[:8],
        "open_questions": open_q[:8],
        "classification": cls,
    }


def _route(category: str, gate_required: bool) -> dict[str, Any]:
    mapping = {
        "BEHOERDEN": ["LEGAL_NAVIGATOR"],
        "RECHT": ["LEGAL_NAVIGATOR"],
        "FINANZEN": ["FINANCE_CONTROLLER"],
        "TECH": ["DEVOPS_ENGINEER"],
        "CONTENT": ["CONTENT_PRODUCER"],
        "SALES": ["FUNNEL_BUILDER"],
    }
    agents = mapping.get(category, ["GENERALIST"])
    tasks = []
    for i, a in enumerate(agents, start=1):
        tasks.append(
            {
                "task_id": f"T{i:03d}",
                "agent": a,
                "objective": f"Handle category '{category}' end-to-end with required outputs.",
                "gate_required": bool(gate_required),
            }
        )
    return {
        "primary_agents": agents,
        "tasks": tasks,
        "rationale": "Agents selected via static mapping (edit as needed).",
    }


def _append_audit(audit_path: Path, event: dict[str, Any]) -> None:
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    with audit_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")


def run_governor(intake: dict[str, Any], write_outputs: bool) -> dict[str, Any]:
    gate_obj = gate_only(intake)
    category = gate_obj["classification"]["category"]
    routing = _route(category, gate_required=gate_obj["gate"])

    writes_enabled = _allow_writes() and bool(write_outputs)
    out_base = _out_dir() / "cases" / intake["case_id"]
    audit_path = out_base / "audit.jsonl"

    if writes_enabled:
        out_base.mkdir(parents=True, exist_ok=True)
        (out_base / "intake.json").write_text(json.dumps(intake, ensure_ascii=False, indent=2), encoding="utf-8")
        (out_base / "classification.json").write_text(
            json.dumps(gate_obj["classification"], ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (out_base / "routing.json").write_text(
            json.dumps({"case_id": intake["case_id"], **routing}, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (out_base / "gate.json").write_text(
            json.dumps(
                {k: gate_obj[k] for k in ["case_id", "gate", "risk", "reasons", "open_questions"]},
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

        risk = gate_obj["risk"]
        reasons = gate_obj["reasons"]
        rm = [
            "# Risk Matrix",
            "",
            f"- Case: **{intake['case_id']}**",
            f"- Category: **{category}**",
            "",
            "| Dimension | Score |",
            "|---|---:|",
        ]
        for dim in ["legal", "financial", "public", "security", "operational"]:
            rm.append(f"| {dim} | {risk.get(dim, 0)} |")
        rm += ["", "## Reasons"] + [f"- {r}" for r in reasons] + [""]
        (out_base / "risk_matrix.md").write_text("\n".join(rm), encoding="utf-8")

        report = (
            [
                f"# Run Report — {intake['case_id']}",
                "",
                f"- Timestamp: {_utc_ts()}",
                f"- Category: {category} (confidence={gate_obj['classification']['confidence']:.2f})",
                f"- Gate: {'TRUE' if gate_obj['gate'] else 'FALSE'}",
                "",
                "## Primary agents",
                "",
                f"- {', '.join(routing['primary_agents'])}",
                "",
                "## Open questions",
                "",
            ]
            + ([f"- {q}" for q in gate_obj["open_questions"]] if gate_obj["open_questions"] else ["- None"])
            + [""]
        )
        (out_base / "run_report.md").write_text("\n".join(report), encoding="utf-8")

    events = [
        {
            "ts": _utc_ts(),
            "case_id": intake["case_id"],
            "event_type": "classification",
            "actor": "META_GOVERNOR",
            "summary": f"Classified as {category} (conf={gate_obj['classification']['confidence']:.2f})",
            "data": gate_obj["classification"],
        },
        {
            "ts": _utc_ts(),
            "case_id": intake["case_id"],
            "event_type": "gate_decision",
            "actor": "META_GOVERNOR",
            "summary": f"Gate={'TRUE' if gate_obj['gate'] else 'FALSE'}",
            "data": {k: gate_obj[k] for k in ["gate", "risk", "reasons", "open_questions"]},
        },
        {
            "ts": _utc_ts(),
            "case_id": intake["case_id"],
            "event_type": "routing",
            "actor": "META_GOVERNOR",
            "summary": f"Routed to {routing['primary_agents']}",
            "data": routing,
        },
    ]
    if writes_enabled:
        for e in events:
            _append_audit(audit_path, e)

    return {
        "case_id": intake["case_id"],
        "category": category,
        "confidence": gate_obj["classification"]["confidence"],
        "gate": gate_obj["gate"],
        "risk": gate_obj["risk"],
        "reasons": gate_obj["reasons"],
        "open_questions": gate_obj["open_questions"],
        "routing": routing,
        "writes_enabled": writes_enabled,
        "output_path": str(out_base) if writes_enabled else None,
        "audit_events": events,
    }


def tail_audit(case_id: str, n: int = 50) -> dict[str, Any]:
    out_base = _out_dir() / "cases" / case_id
    audit_path = out_base / "audit.jsonl"
    if not audit_path.exists():
        return {
            "case_id": case_id,
            "events": [],
            "note": "No audit file found (writes disabled or case not run with writes).",
        }
    lines = audit_path.read_text(encoding="utf-8").splitlines()
    tail = lines[-max(1, n) :]
    events = []
    for ln in tail:
        try:
            events.append(json.loads(ln))
        except Exception:
            continue
    return {"case_id": case_id, "events": events}
