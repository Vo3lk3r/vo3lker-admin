"""
Rule-based evaluation on normalized runs.jsonl.

Metrics computed:
- format_adherence: headings "Kurzfassung" and "Profiversion"
- completeness: intermediate stages present + final present
"""

import argparse
import json
import re
import statistics
from typing import Any

from jsonschema import validate


def load_schema(path: str) -> dict[str, Any]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def read_jsonl(path: str) -> list[dict[str, Any]]:
    items = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                items.append(json.loads(line))
    return items


def has_required_sections(text: str) -> bool:
    patterns = [r"(?im)^\\s*kurzfassung\\b", r"(?im)^\\s*profiversion\\b"]
    return all(re.search(p, text or "") for p in patterns)


def rule_scores(run: dict[str, Any]) -> dict[str, Any]:
    final_text = ((run.get("final") or {}).get("text") or "").strip()

    if not final_text:
        format_score, format_reason = 1, "final.text missing/empty"
    elif has_required_sections(final_text):
        format_score, format_reason = 5, "Kurzfassung + Profiversion present"
    else:
        format_score, format_reason = 3, "Missing one or both required headings"

    has_an = bool(((run.get("analyzer") or {}).get("text") or "").strip())
    has_pr = bool(((run.get("processor") or {}).get("text") or "").strip())
    has_re = bool(((run.get("reviewer") or {}).get("text") or "").strip())

    if final_text and has_an and has_pr and has_re:
        completeness = 5
    elif final_text and (has_an or has_pr or has_re):
        completeness = 4
    elif final_text:
        completeness = 3
    else:
        completeness = 1

    return {
        "format_adherence": {"score": format_score, "reason": format_reason},
        "completeness": {
            "score": completeness,
            "reason": f"analyzer={has_an}, processor={has_pr}, reviewer={has_re}, final={bool(final_text)}",
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True, help="runs.jsonl")
    ap.add_argument("--report", required=True, help="report.json")
    ap.add_argument("--schema", default="schema.json", help="schema.json path")
    args = ap.parse_args()

    schema = load_schema(args.schema)
    runs = read_jsonl(args.runs)

    report = {"runs": [], "summary": {}}
    for r in runs:
        schema_ok, schema_err = True, None
        try:
            validate(instance=r, schema=schema)
        except Exception as e:
            schema_ok, schema_err = False, str(e)

        rs = rule_scores(r)
        report["runs"].append(
            {"query_id": r.get("query_id"), "schema_ok": schema_ok, "schema_error": schema_err, "scores": rs}
        )

    def collect(metric: str) -> list[int]:
        vals = []
        for item in report["runs"]:
            v = item["scores"].get(metric, {}).get("score")
            if isinstance(v, int):
                vals.append(v)
        return vals

    for metric in ["format_adherence", "completeness"]:
        vals = collect(metric)
        if vals:
            report["summary"][metric] = {
                "n": len(vals),
                "mean": round(statistics.mean(vals), 3),
                "median": statistics.median(vals),
                "min": min(vals),
                "max": max(vals),
            }

    with open(args.report, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"Wrote {args.report}")
    print("Summary:")
    for k, v in report["summary"].items():
        print(f"  {k}: {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
