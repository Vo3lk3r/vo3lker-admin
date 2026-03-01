#!/usr/bin/env python3
"""Apply a named check rollout profile to config/check_rollout.json."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profiles", default="config/check_rollout_profiles.json")
    parser.add_argument("--source", default="config/check_rollout.json")
    parser.add_argument("--profile", required=True)
    parser.add_argument("--out", default="config/check_rollout.json")
    args = parser.parse_args()

    profiles_cfg = load_json(Path(args.profiles))
    source_cfg = load_json(Path(args.source))
    profiles = profiles_cfg.get("profiles", {})
    profile = profiles.get(args.profile)
    if profile is None:
        print(f"[FAIL] unknown profile: {args.profile}")
        return 2

    # Build index of known checks from current rollout file.
    by_id: dict[str, dict] = {}
    for section in ("required", "warn_only"):
        for item in source_cfg.get(section, []):
            by_id[item["id"]] = item

    missing: list[str] = []
    new_required: list[dict] = []
    new_warn: list[dict] = []

    for cid in profile.get("required", []):
        if cid not in by_id:
            missing.append(cid)
            continue
        new_required.append(by_id[cid])
    for cid in profile.get("warn_only", []):
        if cid not in by_id:
            missing.append(cid)
            continue
        new_warn.append(by_id[cid])

    if missing:
        print("[FAIL] profile references unknown checks:")
        for cid in sorted(set(missing)):
            print(f" - {cid}")
        return 2

    merged = {"required": new_required, "warn_only": new_warn}
    out_path = Path(args.out)
    out_path.write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] applied profile '{args.profile}' -> {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
