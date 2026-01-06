from __future__ import annotations

import argparse
import sys
from pathlib import Path

from promptops.packer import pack_prompts
from promptops.validator import validate_prompts_file


def _parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="PromptOps: validate and pack prompts.json")
    p.add_argument("command", choices=["validate", "pack"], help="Command to run")
    p.add_argument("--prompts", default="prompts.json", help="Path to prompts.json")
    p.add_argument("--out", default="output", help="Output directory for pack command")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv or sys.argv[1:])
    prompts_path = Path(args.prompts).resolve()

    if args.command == "validate":
        result = validate_prompts_file(prompts_path)
        if result.ok:
            print("OK: prompts.json is valid")
            return 0
        for err in result.errors:
            print(f"ERROR: {err}")
        return 1

    if args.command == "pack":
        out_dir = Path(args.out).resolve()
        result = pack_prompts(prompts_path, out_dir)
        if result.validation.ok:
            print(f"OK: wrote {result.markdown_path}")
            print(f"OK: wrote {result.zip_path}")
            return 0
        for err in result.validation.errors:
            print(f"ERROR: {err}")
        print("pack failed: validation errors")
        return 1

    return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
