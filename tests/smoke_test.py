import sys
import subprocess
from pathlib import Path


def main() -> int:
    project_root = Path(__file__).resolve().parents[1]
    main_py = project_root / "main.py"

    if not main_py.exists():
        print(f"ERROR: {main_py} not found")
        return 2

    # Run the main script
    try:
        subprocess.run([sys.executable, str(main_py)], check=True)
    except subprocess.CalledProcessError as e:
        print("ERROR: running main.py failed:", e)
        return 3

    out_dir = project_root / "output"
    if not out_dir.exists():
        print("ERROR: output/ directory not found after running main.py")
        return 4

    reports = sorted(out_dir.glob("report_*.txt"), key=lambda p: p.stat().st_mtime)
    if not reports:
        print("ERROR: no report_*.txt files found in output/")
        return 5

    latest = reports[-1]
    print("Smoke test passed. Latest report:", latest)

    # Print a short preview of the report
    try:
        with latest.open("r", encoding="utf-8") as f:
            print(f"\n--- Report preview ({latest.name}) ---\n")
            for i, line in enumerate(f):
                print(line.rstrip())
                if i >= 9:
                    break
    except Exception as e:
        print("WARNING: could not read report file:", e)

    return 0


if __name__ == "__main__":
    sys.exit(main())
