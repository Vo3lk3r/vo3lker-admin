from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


def slug(s: str) -> str:
    s = s.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "_", s)
    s = re.sub(r"_+", "_", s).strip("_")
    return s[:48] if s else "q"


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--in", dest="inp", required=True, help="Path to queries.json")
    p.add_argument("--out", dest="outp", default="eval/baseline/scenarios.jsonl")
    p.add_argument("--field", default="prompt", help="Field name to use as prompt if input is dict list")
    args = p.parse_args()

    src = Path(args.inp)
    data = json.loads(src.read_text(encoding="utf-8"))

    scenarios: list[dict[str, Any]] = []
    if isinstance(data, list):
        for i, item in enumerate(data, start=1):
            if isinstance(item, str):
                prompt = item
            elif isinstance(item, dict):
                prompt = str(item.get(args.field) or item.get("query") or item.get("text") or "")
            else:
                prompt = str(item)
            sid = f"q_{i:03d}_{slug(prompt)[:16]}"
            scenarios.append(
                {"id": sid, "category": "imported", "input": {"prompt": prompt}, "meta": {"source": str(src.name)}}
            )
    elif isinstance(data, dict):
        # if dict, try keys as prompts
        for i, (k, v) in enumerate(list(data.items()), start=1):
            prompt = str(v) if isinstance(v, str) else str(k)
            sid = f"q_{i:03d}_{slug(prompt)[:16]}"
            scenarios.append(
                {"id": sid, "category": "imported", "input": {"prompt": prompt}, "meta": {"source": str(src.name)}}
            )
    else:
        raise SystemExit("Unsupported JSON structure")

    outp = Path(args.outp)
    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.write_text("\n".join(json.dumps(s, ensure_ascii=False) for s in scenarios) + "\n", encoding="utf-8")
    print(f"Wrote {len(scenarios)} scenarios to {outp}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
