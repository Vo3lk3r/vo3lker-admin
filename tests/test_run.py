import shutil
import sys
import tempfile
from pathlib import Path

# Ensure project root (workspace) is on sys.path so `from src import ...` works
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.automation import run_automation


def main() -> None:
    tmpdir = Path(tempfile.mkdtemp())
    try:
        data_dir = tmpdir / "data"
        data_dir.mkdir()
        input_file = data_dir / "input.txt"
        sample_text = "Hello world\nThis is a smoke test for automation baseline.\n"
        input_file.write_text(sample_text, encoding="utf-8")

        rc = run_automation(project_root=tmpdir, input_path_str="data/input.txt", output_dir_str="output")
        if rc != 0:
            print("ERROR: run_automation returned non-zero:", rc)
            sys.exit(2)

        out_dir = tmpdir / "output"
        reports = sorted(out_dir.glob("report_*.txt"))
        if not reports:
            print("ERROR: no report found in output directory")
            sys.exit(3)

        report = reports[-1]
        content = report.read_text(encoding="utf-8")
        if "Characters:" not in content or "Preview:" not in content:
            print("ERROR: report content missing expected sections")
            print(content)
            sys.exit(4)

        print("SMOKE TEST: OK - report created:", report)
        sys.exit(0)
    finally:
        try:
            shutil.rmtree(tmpdir)
        except Exception:
            pass


if __name__ == "__main__":
    main()
