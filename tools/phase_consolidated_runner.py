#!/usr/bin/env python3
"""Unified runner for phase scripts to reduce workflow duplication."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


TOPIC_TO_SCRIPT = {
    "kpi-targets": "phase{phase}_kpi_target_derivation.py",
    "governance-dashboard": "phase{phase}_governance_dashboard.py",
    "risk-register": "phase{phase}_risk_register_automation.py",
    "incident-recovery": "phase{phase}_incident_recovery_crossphase_program.py",
    "eval-lifecycle": "phase{phase}_eval_profile_lifecycle_gate.py",
    "slo-burnrate": "phase{phase}_cross_agent_slo_burnrate_tracking.py",
    "compliance-pack": "phase{phase}_compliance_evidence_pack.py"
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", type=int, required=True)
    parser.add_argument("--topic", required=True, choices=sorted(TOPIC_TO_SCRIPT.keys()))
    parser.add_argument("--python", default=sys.executable)
    args = parser.parse_args()

    script_name = TOPIC_TO_SCRIPT[args.topic].format(phase=args.phase)
    script_path = Path("tools") / script_name
    if not script_path.exists():
        print(f"[FAIL] missing script for phase={args.phase}, topic={args.topic}: {script_path}")
        return 2

    cmd = [args.python, str(script_path)]
    print(f"$ {' '.join(cmd)}")
    result = subprocess.run(cmd, check=False)
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
