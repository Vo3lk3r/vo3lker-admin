"""Local-first router (MVP skeleton)."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass
class RouteDecision:
    task_id: str
    route: str
    risks: list[str]
    reasons: list[str]
    required_manual_gate: bool
    output_paths: list[str]


def load_yaml(p: Path) -> dict:
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def is_safe_repo_relative_path(task_path: str) -> bool:
    p = task_path.replace("\\", "/")
    if p.startswith("/") or p.startswith("./") or p.startswith(".\\"):
        return False
    return "/../" not in f"/{p}/" and not p.startswith("../")


def detect_risks(text: str, risk_triggers: dict) -> list[str]:
    t = text.lower()
    risks = []
    for risk, keys in (risk_triggers or {}).items():
        if any(k.lower() in t for k in keys):
            risks.append(risk)
    return sorted(set(risks))


def policy_blocked(task_path: str, publish_policy: dict) -> bool:
    lowered = task_path.lower()
    # Minimal placeholder. Codex should implement glob matching via pathspec or fnmatch.
    for pat in publish_policy.get("blocklisted_paths", []):
        token = pat.replace("**", "").replace("*", "").lower()
        if token and token in lowered:
            return True
    for ext in publish_policy.get("blocklisted_extensions", []):
        if lowered.endswith(ext.lower()):
            return True
    return False


def decide(task_id: str, task_text: str, task_path: str, cfg_dir: Path) -> RouteDecision:
    router_rules = load_yaml(cfg_dir / "router_rules.yml")
    publish_policy = load_yaml(cfg_dir / "publish_policy.yml")
    risks = detect_risks(task_text, router_rules.get("risk_triggers", {}))

    if not is_safe_repo_relative_path(task_path):
        return RouteDecision(task_id, "manual_review", risks, ["Unsafe task path"], True, [])

    if policy_blocked(task_path, publish_policy):
        return RouteDecision(task_id, "manual_review", risks, ["Policy blocklisted"], True, [])

    if any(r in ("legal", "public", "money") for r in risks):
        return RouteDecision(task_id, "api_final_gate", risks, ["High-stakes risk"], True, [])

    return RouteDecision(task_id, "local", risks, ["Default local-first"], False, [])


def audit_log(decision: RouteDecision, audit_dir: Path) -> Path:
    audit_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "task_id": decision.task_id,
        "route": decision.route,
        "risks": decision.risks,
        "reasons": decision.reasons,
        "required_manual_gate": decision.required_manual_gate,
        "output_paths": decision.output_paths,
        "ts": int(time.time()),
    }
    p = audit_dir / f"{decision.task_id}__decision.json"
    p.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return p


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--task-id", default="demo-001")
    ap.add_argument("--text", default="YouTube publish")
    ap.add_argument("--path", default="vo3lkr_local_system/inbox/demo.txt")
    ap.add_argument("--cfg", default="vo3lkr_local_system/config")
    ap.add_argument("--audit", default="vo3lkr_local_system/logs/audit")
    ap.add_argument("--require-path-exists", action="store_true")
    args = ap.parse_args()

    p = Path(args.path)
    if args.require_path_exists and not p.exists():
        print(f"Fehler: Task-Pfad existiert nicht: {args.path}")
        raise SystemExit(2)

    d = decide(args.task_id, args.text, args.path, Path(args.cfg))
    audit_log(d, Path(args.audit))
    print(f"Entscheidung: {d.route} | Risiken: {','.join(d.risks) if d.risks else 'keine'}")
