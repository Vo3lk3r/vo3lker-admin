from __future__ import annotations

import argparse
import json
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", dest="outp", default="eval/baseline/scenarios.jsonl")
    args = ap.parse_args()

    data = json.loads(Path(args.inp).read_text(encoding="utf-8"))
    outp = Path(args.outp)
    outp.parent.mkdir(parents=True, exist_ok=True)

    lines = []
    for item in data:
        qid = item["query_id"]
        category = qid.split("_", 1)[0]

        # expectations
        exp = {"exit_code": item.get("expected_exit_code", 0)}
        contains = []
        if item.get("error_contains"):
            contains.append(item["error_contains"])
        if item.get("output_contains"):
            contains.append(item["output_contains"])
        exp["contains"] = [c for c in contains if c]

        # optional: require steps appear in output (only if your scripts print them)
        steps = item.get("expected_steps") or item.get("expected_checks") or []
        if steps:
            exp["contains"] += [str(s) for s in steps]

        scenario = {
            "id": qid,
            "category": category,
            "input": {"command": item.get("command", ""), "prompt": item.get("command", "")},
            "expect": exp,
            "meta": {"source": "eval/queries.json", "tags": ["cli"]},
        }
        lines.append(json.dumps(scenario, ensure_ascii=False))

    outp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {len(lines)} scenarios -> {outp}")


if __name__ == "__main__":
    main()
