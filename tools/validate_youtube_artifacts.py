from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


ROOT = _repo_root()
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from youtube_factory.utils.validation import (  # noqa: E402
    validate_batch_last,
    validate_master_summary,
    validate_run_manifest,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate youtube_factory artifacts")
    parser.add_argument("--batch", type=str, default="", help="Path to batch_last.json")
    parser.add_argument("--summary", type=str, default="", help="Path to master summary.json")
    parser.add_argument("--run-manifest", action="append", default=[], help="Path to run_manifest.json")
    args = parser.parse_args()

    root = ROOT
    errors: list[str] = []

    if args.batch:
        errors.extend(
            validate_batch_last(
                (root / args.batch).resolve() if not Path(args.batch).is_absolute() else Path(args.batch)
            )
        )

    if args.summary:
        summary_path = (root / args.summary).resolve() if not Path(args.summary).is_absolute() else Path(args.summary)
        errors.extend(validate_master_summary(summary_path))

    for manifest in args.run_manifest:
        mpath = (root / manifest).resolve() if not Path(manifest).is_absolute() else Path(manifest)
        errors.extend(validate_run_manifest(mpath))

    payload = {"ok": len(errors) == 0, "errors": errors}
    print(json.dumps(payload, ensure_ascii=False))
    return 0 if payload["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
