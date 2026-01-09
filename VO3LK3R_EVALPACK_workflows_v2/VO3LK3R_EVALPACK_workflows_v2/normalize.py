"""
Normalize raw API responses into the standardized schema.json and write normalized JSONL.

Input: runs_raw.jsonl from collect_workflow_runs.py
Output: runs.jsonl matching schema.json for evaluation.

Heuristics:
- If raw_response.outputs exists with keys analyzer/processor/reviewer/final -> map them
- Else if raw_response.result/output/text/message -> map to final.text
- Else dump raw_response as JSON into final.text
"""

import argparse
import json
from typing import Any


def read_jsonl(path: str):
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)


def stringify(x: Any) -> str:
    if x is None:
        return ""
    if isinstance(x, str):
        return x
    try:
        return json.dumps(x, ensure_ascii=False, indent=2)
    except Exception:
        return str(x)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True, help="runs_raw.jsonl")
    ap.add_argument("--out", dest="out", required=True, help="runs.jsonl")
    args = ap.parse_args()

    with open(args.out, "w", encoding="utf-8") as out:
        for r in read_jsonl(args.inp):
            raw = r.get("raw_response") or {}
            outputs = raw.get("outputs") if isinstance(raw, dict) else None

            analyzer = processor = reviewer = ""
            final_text = ""

            meta = r.get("meta") or {}
            if isinstance(raw, dict) and isinstance(raw.get("meta"), dict):
                meta.update(raw["meta"])

            if isinstance(outputs, dict):
                analyzer = stringify(outputs.get("analyzer"))
                processor = stringify(outputs.get("processor"))
                reviewer = stringify(outputs.get("reviewer"))
                final_text = stringify(outputs.get("final") or outputs.get("output") or outputs.get("result"))
            else:
                if isinstance(raw, dict):
                    final_text = stringify(
                        raw.get("final")
                        or raw.get("result")
                        or raw.get("output")
                        or raw.get("text")
                        or raw.get("message")
                        or raw
                    )
                else:
                    final_text = stringify(raw)

            norm = {
                "query_id": r.get("query_id") or "",
                "query": r.get("query") or "",
                "workflow_id": r.get("workflow_id") or "",
                "analyzer": {"text": analyzer},
                "processor": {"text": processor},
                "reviewer": {"text": reviewer},
                "final": {"text": final_text},
                "raw_response": raw if isinstance(raw, dict) else {"raw": stringify(raw)},
                "meta": meta,
            }
            out.write(json.dumps(norm, ensure_ascii=False) + "\\n")

    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
