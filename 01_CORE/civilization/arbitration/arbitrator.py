from __future__ import annotations

from typing import Any

from civilization.civ_common import ROOT, append_text_log, audit_event, now_iso, read_json, write_json

VOTES_FILE = ROOT / "01_CORE" / "civilization" / "arbitration" / "decision_votes.json"
LOG_FILE = ROOT / "01_CORE" / "monitoring" / "logs" / "civ_engine.log"


def _score(proposal: dict[str, Any]) -> float:
    impact = float(proposal.get("impact", 0.0))
    effort = float(proposal.get("effort", 0.0))
    risk = float(proposal.get("risk", 0.0))
    policy_fit = float(proposal.get("policy_fit", 0.0))
    return round((impact * 0.45) + (policy_fit * 0.35) - (effort * 0.10) - (risk * 0.10), 6)


def arbitrate(proposals: list[dict[str, Any]], approval_required_threshold: float = 0.2) -> dict[str, Any]:
    scored: list[dict[str, Any]] = []
    for item in proposals:
        row = dict(item)
        row["score"] = _score(item)
        scored.append(row)

    scored.sort(key=lambda r: (-float(r.get("score", 0.0)), str(r.get("id", ""))))

    winner = scored[0] if scored else None
    runner_up = scored[1] if len(scored) > 1 else None
    require_approval = False
    if winner and runner_up:
        require_approval = abs(float(winner["score"]) - float(runner_up["score"])) < approval_required_threshold

    decision = {
        "time": now_iso(),
        "winner": winner,
        "runner_up": runner_up,
        "require_approval": require_approval,
        "proposals": scored,
    }

    history = read_json(VOTES_FILE, [])
    if not isinstance(history, list):
        history = []
    history.append(decision)
    write_json(VOTES_FILE, history)

    append_text_log(LOG_FILE, f"arbitration_decision winner={winner.get('id') if winner else 'none'} approval={require_approval}")
    audit_event("arbitration_decision", {"winner": winner, "require_approval": require_approval})
    return decision
