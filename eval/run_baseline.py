"""Baseline suite runner (starter).

Goal:
- Run a frozen, deterministic suite of scenarios
- Produce:
  - eval_out/baseline_results.json
  - eval_out/baseline_summary.md
- Report pass-rate and top failure reasons

Integration point:
- Implement evaluate_one_scenario(scenario) to call your real pipeline/evaluators.

Exit codes:
- 0 = ok (pass-rate >= threshold)
- 10 = below threshold (quality gate)
- 2 = runtime error
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Tuple

EXIT_FAIL = 10
EXIT_ERR = 2

DEFAULT_THRESHOLD = float(os.getenv("VO3LKR_BASELINE_PASSRATE_MIN", "0.70"))
DEFAULT_SEED = int(os.getenv("VO3LKR_BASELINE_SEED", "1337"))


def _git_sha() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception:
        return "unknown"


def _read_jsonl(path: Path) -> List[Dict[str, Any]]:
    scenarios: List[Dict[str, Any]] = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if not ln:
            continue
        scenarios.append(json.loads(ln))
    return scenarios


def evaluate_one_scenario(s: Dict[str, Any]) -> Dict[str, Any]:
    """
    TODO: Replace this stub with your actual evaluation call.

    Return object contract:
    - pass: bool
    - score: float (0..1)
    - reason_codes: list[str]
    - details: dict
    """
    prompt = ((s.get("input") or {}).get("prompt") or "").strip()
    if not prompt:
        return {"pass": False, "score": 0.0, "reason_codes": ["EMPTY_PROMPT"], "details": {}}

    # Stub: always pass with a medium score.
    return {"pass": True, "score": 0.8, "reason_codes": [], "details": {}}


def _check_expectations(s: Dict[str, Any], result: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """Lightweight optional assertions based on scenario.expect."""
    expect = s.get("expect") or {}
    reasons: List[str] = []

    score = float(result.get("score") or 0.0)
    min_score = expect.get("min_score")
    if min_score is not None and score < float(min_score):
        reasons.append("MIN_SCORE")

    # For text outputs you can add contains/regex; here we only support simple keys on details/text.
    must_include = expect.get("must_include") or []
    text = json.dumps(result.get("details") or {}, ensure_ascii=False)
    for needle in must_include:
        if needle not in text:
            reasons.append(f"MISSING:{needle}")

    must_not = expect.get("must_not_include") or []
    for needle in must_not:
        if needle in text:
            reasons.append(f"FORBIDDEN:{needle}")

    return (len(reasons) == 0), reasons


def run(scenarios_path: Path, out_dir: Path, threshold: float, seed: int, limit: int | None) -> Dict[str, Any]:
    scenarios = _read_jsonl(scenarios_path)
    scenarios.sort(key=lambda x: str(x.get("id", "")))

    if limit is not None:
        scenarios = scenarios[: max(0, int(limit))]

    results: List[Dict[str, Any]] = []
    fail_reasons: Dict[str, int] = {}

    passed = 0
    for s in scenarios:
        res = evaluate_one_scenario(s)
        ok, extra = _check_expectations(s, res)
        scenario_pass = bool(res.get("pass")) and ok

        reason_codes = list(res.get("reason_codes") or [])
        reason_codes += extra
        if not scenario_pass and not reason_codes:
            reason_codes = ["FAILED"]

        for rc in reason_codes:
            fail_reasons[rc] = fail_reasons.get(rc, 0) + (0 if scenario_pass else 1)

        results.append({
            "id": s.get("id"),
            "category": s.get("category"),
            "pass": scenario_pass,
            "score": float(res.get("score") or 0.0),
            "reason_codes": reason_codes,
        })
        passed += 1 if scenario_pass else 0

    total = len(results)
    pass_rate = passed / max(1, total)

    payload = {
        "git_sha": _git_sha(),
        "seed": seed,
        "threshold": threshold,
        "total": total,
        "passed": passed,
        "pass_rate": pass_rate,
        "top_fail_reasons": sorted(fail_reasons.items(), key=lambda kv: kv[1], reverse=True)[:10],
        "results": results,
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "baseline_results.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        f"# Baseline Summary",
        "",
        f"- git_sha: `{payload['git_sha']}`",
        f"- seed: `{seed}`",
        f"- threshold: `{threshold:.2f}`",
        f"- total: `{total}`",
        f"- passed: `{passed}`",
        f"- pass_rate: `{pass_rate:.3f}`",
        "",
        "## Top failure reasons",
        "",
    ]
    if payload["top_fail_reasons"]:
        for rc, n in payload["top_fail_reasons"]:
            lines.append(f"- `{rc}`: {n}")
    else:
        lines.append("- None")
    lines.append("")
    (out_dir / "baseline_summary.md").write_text("\n".join(lines), encoding="utf-8")

    return payload


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--scenarios", default="eval/baseline/scenarios.jsonl", help="Path to scenarios.jsonl")
    p.add_argument("--out", default="eval_out", help="Output directory")
    p.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    p.add_argument("--seed", type=int, default=DEFAULT_SEED)
    p.add_argument("--limit", type=int, default=None)
    args = p.parse_args()

    try:
        payload = run(Path(args.scenarios), Path(args.out), float(args.threshold), int(args.seed), args.limit)
        return 0 if payload["pass_rate"] >= float(args.threshold) else EXIT_FAIL
    except Exception:
        return EXIT_ERR


if __name__ == "__main__":
    raise SystemExit(main())
