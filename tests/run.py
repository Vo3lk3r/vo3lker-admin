import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def _find_latest_report(out_dir: Path) -> Path | None:
    reports = sorted(out_dir.glob("report_*.txt"), key=lambda p: p.stat().st_mtime)
    return reports[-1] if reports else None


def _validate_report(report_path: Path) -> None:
    content = report_path.read_text(encoding="utf-8")
    required = ["Report generated at", "Project root:", "Input file:", "Characters:", "Lines:", "Preview:"]
    missing = [x for x in required if x not in content]
    if missing:
        raise ValueError(f"report missing sections: {missing}")


def run_smoke_isolated() -> int:
    """Fast, isolated smoke test.

    Uses a temporary project root, calls run_automation directly, and validates a report was created.
    """
    project_root = Path(tempfile.mkdtemp())
    try:
        # Ensure project root (workspace) is on sys.path so `from src import ...` works
        workspace_root = Path(__file__).resolve().parents[1]
        sys.path.insert(0, str(workspace_root))

        from src.automation import run_automation

        data_dir = project_root / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        input_file = data_dir / "input.txt"
        input_file.write_text("Hello world\nThis is a smoke test for automation baseline.\n", encoding="utf-8")

        rc = run_automation(project_root=project_root, input_path_str="data/input.txt", output_dir_str="output")
        if rc != 0:
            print("ERROR: run_automation returned non-zero:", rc)
            return 2

        out_dir = project_root / "output"
        latest = _find_latest_report(out_dir)
        if not latest:
            print("ERROR: no report_*.txt files found in temp output/")
            return 3

        try:
            _validate_report(latest)
        except Exception as e:
            print("ERROR: report validation failed:", e)
            print(latest.read_text(encoding="utf-8"))
            return 4

        print("SMOKE (isolated): OK - report created:", latest)
        return 0
    finally:
        try:
            shutil.rmtree(project_root)
        except Exception:
            pass


def run_e2e_workspace(input_path: str, out_dir: str) -> int:
    """E2E workspace test.

    Runs main.py (CLI surface), then validates a report exists in the requested out dir.
    """
    project_root = Path(__file__).resolve().parents[1]
    main_py = project_root / "main.py"

    if not main_py.exists():
        print(f"ERROR: {main_py} not found")
        return 10

    try:
        subprocess.run(
            [sys.executable, str(main_py), "--input", input_path, "--out", out_dir],
            check=True,
            cwd=str(project_root),
        )
    except subprocess.CalledProcessError as e:
        print("ERROR: running main.py failed:", e)
        return 11

    out_path = (project_root / out_dir).resolve() if not Path(out_dir).is_absolute() else Path(out_dir).resolve()
    if not out_path.exists():
        print(f"ERROR: output directory not found after running main.py: {out_path}")
        return 12

    latest = _find_latest_report(out_path)
    if not latest:
        print(f"ERROR: no report_*.txt files found in {out_path}")
        return 13

    try:
        _validate_report(latest)
    except Exception as e:
        print("ERROR: report validation failed:", e)
        print(latest.read_text(encoding="utf-8"))
        return 14

    print("E2E (workspace): OK - latest report:", latest)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="tests/run.py", description="Vo3lk3r consolidated smoke + E2E test runner")
    p.add_argument("--mode", choices=["smoke", "e2e", "all"], default="all")
    p.add_argument("--input", default="data/input.txt")
    p.add_argument("--out", default="output")
    return p


def main() -> int:
    args = build_parser().parse_args()

    if args.mode in ("smoke", "all"):
        rc = run_smoke_isolated()
        if rc != 0:
            return rc

    if args.mode in ("e2e", "all"):
        rc = run_e2e_workspace(input_path=args.input, out_dir=args.out)
        if rc != 0:
            return rc

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
