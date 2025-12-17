from __future__ import annotations

import argparse
import sys

from src.automation import run_automation


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="vo3lkr-setup-check")
    p.add_argument(
        "--input",
        default="data/input.txt",
        help="Input file OR directory path (relative to project root or absolute).",
    )
    p.add_argument(
        "--out",
        default="output",
        help="Output directory (relative to project root or absolute).",
    )
    p.add_argument(
        "--zip",
        action="store_true",
        help="Also create a ZIP artifact containing the corresponding report file.",
    )
    p.add_argument(
        "--preview-chars",
        type=int,
        default=200,
        help="How many characters of the input to include as preview in the report.",
    )
    return p


def main() -> None:
    args = build_parser().parse_args()
    rc = run_automation(
        input_path_str=args.input,
        output_dir_str=args.out,
        zip_enabled=bool(args.zip),
        preview_chars=int(args.preview_chars),
    )
    sys.exit(int(rc))


if __name__ == "__main__":
    main()
