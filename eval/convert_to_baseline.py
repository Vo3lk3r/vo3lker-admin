from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", default="eval/queries.json")
    ap.add_argument("--out", dest="outp", default="eval/baseline/scenarios.jsonl")
    args = ap.parse_args()

    data = json.loads(Path(args.inp).read_text(encoding="utf-8"))
    outp = Path(args.outp)
    outp.parent.mkdir(parents=True, exist_ok=True)

    lines = []
    for item in data:
        qid = item["query_id"]
        category = qid.split("_", 1)[0]

        # Prompt: canonical representation (deterministisch)
        prompt = json.dumps(
            {
                "query_id": qid,
                "test_scenario": item.get("test_scenario", ""),
                "command": item.get("command", ""),
                "description": item.get("description", ""),
                "expected_steps": item.get("expected_steps") or item.get("expected_checks") or [],
                "expected_exit_code": item.get("expected_exit_code"),
                "error_contains": item.get("error_contains", ""),
            },
            ensure_ascii=False,
            sort_keys=True,
        )

        scenario = {
            "id": qid,
            "category": category,
            "input": {"prompt": prompt, "flags": {}},
            "meta": {"source": str(args.inp), "tags": ["cli_spec"]},
        }
        lines.append(json.dumps(scenario, ensure_ascii=False))

    # stable order
    lines.sort(key=lambda s: json.loads(s)["id"])
    outp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {len(lines)} scenarios -> {outp}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
