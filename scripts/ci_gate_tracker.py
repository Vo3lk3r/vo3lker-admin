"""CI Gate Tracker - Monitors baseline evaluation runs for gate activation.

This script tracks baseline evaluation results in CI to determine when
to activate the hard gate (remove || true from workflow).

Policy:
- Track last N runs (default: 10)
- Gate activates when: pass_rate >= threshold for M consecutive runs (default: 5)
- Current threshold: 60% (will increase to 70% after gate activation)

Usage:
    python scripts/ci_gate_tracker.py --run-id $GITHUB_RUN_ID --pass-rate 0.604
"""

import argparse
import json
from datetime import datetime
from pathlib import Path


def load_history(history_file: Path) -> list[dict]:
    """Load gate tracking history."""
    if not history_file.exists():
        return []
    try:
        return json.loads(history_file.read_text())
    except Exception:
        return []


def save_history(history_file: Path, history: list[dict]) -> None:
    """Save gate tracking history."""
    history_file.parent.mkdir(parents=True, exist_ok=True)
    history_file.write_text(json.dumps(history, indent=2) + "\n")


def add_run(
    history: list[dict],
    *,
    run_id: str,
    pass_rate: float,
    threshold: float,
    max_history: int = 10,
) -> list[dict]:
    """Add new run to history (keep last N runs)."""
    history.append(
        {
            "run_id": run_id,
            "timestamp": datetime.now().isoformat(),
            "pass_rate": pass_rate,
            "threshold": threshold,
            "passed": pass_rate >= threshold,
        }
    )
    return history[-max_history:]


def check_gate_ready(
    history: list[dict], *, consecutive_required: int = 5, threshold: float = 0.60
) -> tuple[bool, str]:
    """Check if gate is ready for activation.

    Returns:
        (ready: bool, reason: str)
    """
    if len(history) < consecutive_required:
        return False, f"Not enough runs ({len(history)}/{consecutive_required})"

    # Check last N runs
    recent = history[-consecutive_required:]
    all_passed = all(r["passed"] and r["pass_rate"] >= threshold for r in recent)

    if not all_passed:
        failed_runs = [r["run_id"] for r in recent if not r["passed"]]
        return False, f"Failed runs in last {consecutive_required}: {failed_runs}"

    avg_pass_rate = sum(r["pass_rate"] for r in recent) / len(recent)
    return True, f"✅ Gate ready! Avg pass rate: {avg_pass_rate:.1%} over {consecutive_required} runs"


def main():
    parser = argparse.ArgumentParser(description="Track CI gate readiness")
    parser.add_argument("--run-id", required=True, help="GitHub run ID")
    parser.add_argument("--pass-rate", type=float, required=True, help="Current pass rate (0.0-1.0)")
    parser.add_argument("--threshold", type=float, default=0.60, help="Pass rate threshold (default: 0.60)")
    parser.add_argument(
        "--history-file",
        type=Path,
        default=Path(".github/ci_gate_history.json"),
        help="History file path",
    )
    parser.add_argument(
        "--consecutive",
        type=int,
        default=5,
        help="Consecutive runs required for gate activation",
    )
    parser.add_argument("--check-only", action="store_true", help="Check gate status without recording run")

    args = parser.parse_args()

    history = load_history(args.history_file)

    if not args.check_only:
        history = add_run(
            history,
            run_id=args.run_id,
            pass_rate=args.pass_rate,
            threshold=args.threshold,
        )
        save_history(args.history_file, history)
        print(f"✅ Recorded run {args.run_id} (pass rate: {args.pass_rate:.1%})")

    ready, reason = check_gate_ready(history, consecutive_required=args.consecutive, threshold=args.threshold)

    print(f"\n{'='*70}")
    print(f"Gate Status: {'🟢 READY' if ready else '🟡 NOT READY'}")
    print(f"Reason: {reason}")
    print(f"{'='*70}")

    if ready:
        print("\n📋 Next Steps:")
        print("1. Review .github/workflows/ci-quality.yml")
        print("2. Remove || true from baseline evaluation step")
        print("3. Commit: chore(ci): activate baseline gate (5+ clean runs)")
        print("4. Monitor first gated run for false positives")

    return 0 if ready else 1


if __name__ == "__main__":
    raise SystemExit(main())
