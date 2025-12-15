from src.automation import run_automation
import argparse
import sys


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="vo3lkr-setup-check")
    p.add_argument(
        "--input",
        default="data/input.txt",
        help="Input file path (relative to project root or absolute).",
    )
    p.add_argument(
        "--out",
        default="output",
        help="Output directory (relative to project root or absolute).",
    )
    return p


def main() -> None:
    args = build_parser().parse_args()
    rc = run_automation(input_path_str=args.input, output_dir_str=args.out)
    if isinstance(rc, int) and rc != 0:
        sys.exit(rc)


if __name__ == "__main__":
    main()
