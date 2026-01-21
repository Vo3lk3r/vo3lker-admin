import argparse
import sys
from pathlib import Path

from src.automation import run_automation


def main():
    parser = argparse.ArgumentParser(description="Vo3lk3r Daily Autopilot Wrapper")
    parser.add_argument("--date", help="Process date (YYYY-MM-DD)", required=False)
    parser.add_argument("--config", help="Path to connector config", required=False)
    parser.add_argument("--ssot-root", help="Path to SSoT root directory", required=False)
    parser.add_argument("--out", help="Output directory", required=False)
    parser.add_argument("--reprocess", action="store_true", help="Reprocess existing data")
    parser.add_argument("--limit", type=int, help="Limit number of items processed")
    parser.add_argument("--only", help="Process only specific ID")
    parser.add_argument("--no-digest", action="store_true", help="Skip digest generation")
    parser.add_argument("--dry-run", action="store_true", help="Simulate execution without side effects")

    args = parser.parse_args()

    # Determine project root (assume current working directory)
    project_root = Path.cwd()

    # Determine input path.
    # run_automation requires 'input_path_str'.
    # If ssot-root is provided, we assume it contains the input data.
    # Otherwise fallback to 'data/input.txt' which is the default in AGENTS.md
    if args.ssot_root:
        input_path = str(Path(args.ssot_root))
    else:
        input_path = "data/input.txt"

    # Determine output directory
    output_dir = args.out if args.out else "output"

    print(f"[Autopilot] Starting Daily Run (DryRun={args.dry_run})")
    print(f"[Autopilot] Input: {input_path}")
    print(f"[Autopilot] Output: {output_dir}")

    # Call the core automation logic
    # Note: run_automation does not currently support all flags (date, config, reprocess, etc.)
    # We only pass what it supports.
    # If src.automation needs to be updated to support more, that's a separate task.
    # For now, we bridge the gap for DryRun validation.

    exit_code = run_automation(
        project_root=project_root,
        input_path_str=input_path,
        output_dir_str=output_dir,
        config_path_str=args.config,
        dry_run=args.dry_run,
    )

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
