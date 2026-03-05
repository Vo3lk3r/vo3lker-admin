from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()
CORE_DIR = ROOT / "01_CORE"
PRIME_DIR = CORE_DIR / "prime_directive"
REALITY_DIR = CORE_DIR / "reality_engine"
WORLD_DIR = CORE_DIR / "world_model"
BRAIN_DIR = CORE_DIR / "brain"
LOGS_DIR = CORE_DIR / "monitoring" / "logs"

GOALS_FILE = PRIME_DIR / "goals.json"
RULES_FILE = PRIME_DIR / "system_rules.json"
POLICY_FILE = PRIME_DIR / "strategy_policy.json"
STATUS_FILE = PRIME_DIR / "status.json"
DECISIONS_FILE = PRIME_DIR / "directive_decisions.json"
INTEGRATION_FEED_FILE = PRIME_DIR / "directive_feed.json"

PRIME_LOG = LOGS_DIR / "prime_directive.log"
DECISIONS_LOG = LOGS_DIR / "directive_decisions.log"

if str(PRIME_DIR) not in sys.path:
    sys.path.insert(0, str(PRIME_DIR))

from directive_engine import DirectiveEngine  # noqa: E402


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")


def _ensure_under_root(path: Path) -> Path:
    resolved = path.resolve()
    if resolved != ROOT and ROOT not in resolved.parents:
        raise RuntimeError(f"Path outside sandbox root is not allowed: {resolved}")
    return resolved


def _read_json(path: Path, default: Any) -> Any:
    safe = _ensure_under_root(path)
    try:
        return json.loads(safe.read_text(encoding="utf-8"))
    except Exception:
        return default


def _write_json_atomic(path: Path, value: Any) -> None:
    safe = _ensure_under_root(path)
    safe.parent.mkdir(parents=True, exist_ok=True)
    temp = safe.with_suffix(safe.suffix + ".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=True, indent=2), encoding="utf-8")
    temp.replace(safe)


def _append_log(path: Path, message: str) -> None:
    safe = _ensure_under_root(path)
    safe.parent.mkdir(parents=True, exist_ok=True)
    with safe.open("a", encoding="utf-8") as fh:
        fh.write(f"{_now()} {message}\n")


def _seed_defaults() -> None:
    defaults: dict[Path, Any] = {
        GOALS_FILE: {
            "primary_goal": "autonomous digital ecosystem",
            "financial_target_monthly": 10000,
            "system_goal": "fully autonomous AI OS",
            "updated_at": "",
        },
        RULES_FILE: {
            "network_default": "off",
            "destructive_actions": "approval_required",
            "approval_token": "APPROVE_DESTRUCTIVE_STEP",
            "sandbox_root": str(ROOT),
            "forbidden_actions": [
                "delete_critical_system_files",
                "expose_secrets",
                "operate_outside_sandbox",
                "execute_destructive_without_approval",
            ],
            "updated_at": "",
        },
        POLICY_FILE: {
            "policy": [
                "prioritize_automation_projects",
                "prioritize_scalable_systems",
                "prioritize_reusable_infrastructure",
            ],
            "decision_framework": [
                "goal_alignment_check",
                "risk_evaluation",
                "impact_evaluation",
                "execution_approval",
            ],
            "updated_at": "",
        },
        STATUS_FILE: {"active": False, "loop_count": 0, "errors": 0, "updated_at": ""},
        DECISIONS_FILE: {"generated_at": "", "approved": [], "blocked": [], "events": [], "summary": {}},
        INTEGRATION_FEED_FILE: {
            "generated_at": "",
            "targets": ["Meta Governor", "Reality Engine", "System Brain"],
            "approved": [],
            "blocked": [],
        },
    }
    for path, payload in defaults.items():
        if not _ensure_under_root(path).exists():
            _write_json_atomic(path, payload)
    for log_path in [PRIME_LOG, DECISIONS_LOG]:
        _ensure_under_root(log_path).parent.mkdir(parents=True, exist_ok=True)
        _ensure_under_root(log_path).touch(exist_ok=True)


def _collect_candidate_decisions() -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []

    reality_decisions = _read_json(REALITY_DIR / "decision_feed.json", {})
    if isinstance(reality_decisions, dict):
        for row in reality_decisions.get("decisions", []):
            if isinstance(row, dict):
                candidates.append(
                    {
                        "source": "reality_engine",
                        "action": str(row.get("action", "")),
                        "reason": str(row.get("reason", "")),
                        "destructive": bool(row.get("destructive", False)),
                        "approval_token": str(row.get("approval_token", "")),
                    }
                )

    world_decisions = _read_json(WORLD_DIR / "world_decisions_feed.json", {})
    if isinstance(world_decisions, dict):
        for row in world_decisions.get("decisions", []):
            if isinstance(row, dict):
                candidates.append(
                    {
                        "source": "world_model",
                        "action": str(row.get("action", "")),
                        "reason": str(row.get("reason", "")),
                        "destructive": bool(row.get("destructive", False)),
                        "approval_token": str(row.get("approval_token", "")),
                    }
                )

    brain_decisions = _read_json(BRAIN_DIR / "decisions.json", {})
    if isinstance(brain_decisions, dict):
        for row in brain_decisions.get("decisions", []):
            if isinstance(row, dict):
                candidates.append(
                    {
                        "source": "system_brain",
                        "action": str(row.get("task", "")),
                        "reason": str(row.get("reason", "")),
                        "destructive": bool(row.get("destructive", False)),
                        "approval_token": str(row.get("approval_token", "")),
                    }
                )

    return candidates


def run_loop(sleep_seconds: int, max_loops: int | None = None) -> None:
    _seed_defaults()
    engine = DirectiveEngine()
    loop_count = 0
    errors = 0
    _append_log(PRIME_LOG, "prime_directive_start active=true")

    while True:
        loop_count += 1
        try:
            goals = _read_json(GOALS_FILE, {})
            rules = _read_json(RULES_FILE, {})
            policy = _read_json(POLICY_FILE, {})
            candidates = _collect_candidate_decisions()

            result = engine.evaluate(goals, rules, policy, candidates)
            feed = {
                "generated_at": _now(),
                "targets": ["Meta Governor", "Reality Engine", "System Brain"],
                "approved": result.get("approved", []),
                "blocked": result.get("blocked", []),
            }
            status = {
                "active": True,
                "loop_count": loop_count,
                "errors": errors,
                "updated_at": _now(),
                "candidate_decisions": len(candidates),
                "approved_count": int(result.get("summary", {}).get("approved_count", 0)),
                "blocked_count": int(result.get("summary", {}).get("blocked_count", 0)),
            }

            _write_json_atomic(DECISIONS_FILE, result)
            _write_json_atomic(INTEGRATION_FEED_FILE, feed)
            _write_json_atomic(STATUS_FILE, status)

            _append_log(
                DECISIONS_LOG,
                f"directive_decisions approved={status['approved_count']} blocked={status['blocked_count']} candidates={len(candidates)}",
            )
            _append_log(PRIME_LOG, f"prime_directive_cycle_ok loop={loop_count} candidates={len(candidates)}")
        except Exception as exc:
            errors += 1
            _append_log(PRIME_LOG, f"prime_directive_cycle_error loop={loop_count} errors={errors} message={str(exc)}")

        if max_loops is not None and loop_count >= max_loops:
            break
        time.sleep(sleep_seconds)

    _write_json_atomic(STATUS_FILE, {"active": False, "loop_count": loop_count, "errors": errors, "updated_at": _now()})
    _append_log(PRIME_LOG, f"prime_directive_stop active=false loops={loop_count} errors={errors}")


def main() -> int:
    parser = argparse.ArgumentParser(description="VO3LK3R PRIME DIRECTIVE XOmega10")
    parser.add_argument("--sleep-seconds", type=int, default=30, help="Directive loop interval in seconds.")
    parser.add_argument("--max-loops", type=int, default=None, help="Optional loop cap for smoke checks.")
    args = parser.parse_args()
    if args.sleep_seconds < 1:
        raise SystemExit("--sleep-seconds must be >= 1")

    try:
        run_loop(sleep_seconds=args.sleep_seconds, max_loops=args.max_loops)
    except KeyboardInterrupt:
        _append_log(PRIME_LOG, "prime_directive_interrupt keyboard_interrupt=true")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
