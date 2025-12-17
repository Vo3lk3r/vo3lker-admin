import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path


def _venv_python_for_repo(repo_root: Path) -> Path:
    if os.name == "nt":
        return (repo_root / ".venv" / "Scripts" / "python.exe").resolve()
    return (repo_root / ".venv" / "bin" / "python").resolve()


def _paths_same(a: Path, b: Path) -> bool:
    try:
        return a.resolve().samefile(b.resolve())
    except Exception:
        return str(a.resolve()).lower() == str(b.resolve()).lower()


def _ensure_pdf_deps_or_reexec(mode: str) -> None:
    if mode not in ("pdf", "all"):
        return

    try:
        import reportlab  # noqa: F401
        return
    except Exception:
        pass

    repo_root = Path(__file__).resolve().parents[1]
    venv_py = _venv_python_for_repo(repo_root)
    running_under_venv = _paths_same(Path(sys.executable), venv_py)

    if venv_py.exists() and (not running_under_venv):
        print(f"[INFO] reportlab missing under {sys.executable}; re-exec using: {venv_py}")
        sys.stdout.flush()
        os.execv(str(venv_py), [str(venv_py), *sys.argv])

    print("ERROR: PDF deps missing: cannot import 'reportlab'.")
    print(f"Current interpreter: {sys.executable}")

    if not venv_py.exists():
        print(f"Repo-local venv interpreter not found: {venv_py}")
        if os.name == "nt":
            print("Action: install deps into .venv and re-run:")
            print("  .\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt")
            print("  .\\.venv\\Scripts\\python.exe tests\\run.py --mode all --input data\\input.txt --out output")
        else:
            print("Action: install deps into .venv and re-run:")
            print("  ./.venv/bin/python -m pip install -r requirements.txt")
            print("  ./.venv/bin/python tests/run.py --mode all --input data/input.txt --out output")
        raise SystemExit(90)

    print(f"Repo-local venv interpreter exists: {venv_py}")
    if running_under_venv:
        print("Action: install deps into this interpreter and retry:")
        print(f"  {sys.executable} -m pip install -r requirements.txt")
        raise SystemExit(91)

    raise SystemExit(92)


def _find_project_root(start: Path) -> Path:
    cur = start.resolve()
    for _ in range(12):
        if (cur / "requirements.txt").exists() or (cur / ".git").exists():
            return cur
        if cur.parent == cur:
            break
        cur = cur.parent
    return start.resolve()


def _project_root() -> Path:
    # tests/run.py is expected under <repo>/tests
    here = Path(__file__).resolve()
    return _find_project_root(here.parent)


def _as_path_under_root(path_str: str, root: Path) -> Path:
    p = Path(path_str)
    return p if p.is_absolute() else (root / p)


def _find_latest_report(out_dir: Path) -> Path | None:
    reports = sorted(out_dir.glob("report_*.txt"), key=lambda p: p.stat().st_mtime)
    return reports[-1] if reports else None


def _validate_report(report_path: Path) -> None:
    content = report_path.read_text(encoding="utf-8")

    required_any = [
        ("Report generated at", "Generated at:"),
        ("Project root:", "Workspace root:"),
        ("Input file:", "Input file:"),
        ("Output directory:", "Output directory:"),
        ("Characters:", "Characters:"),
        ("Lines:", "Lines:"),
        ("Preview:", "Preview:"),
    ]
    for a, b in required_any:
        if (a not in content) and (b not in content):
            raise ValueError(f"Missing required marker (either '{a}' or '{b}') in report.")

    if "Schema-Version:" in content and "Schema-Version: " not in content:
        raise ValueError("Schema-Version marker present but empty.")


def _manifest_paths_for_primary(primary: Path) -> tuple[Path, Path]:
    return (
        primary.parent / f"{primary.stem}.manifest.json",
        primary.parent / f"{primary.stem}.manifest.sha256",
    )


def _validate_manifest_files(primary: Path) -> None:
    mj, ms = _manifest_paths_for_primary(primary)
    if not mj.exists():
        raise ValueError(f"Missing manifest json: {mj}")
    if not ms.exists():
        raise ValueError(f"Missing manifest sha256: {ms}")
    if mj.stat().st_size <= 0:
        raise ValueError(f"Manifest json is empty: {mj}")
    if ms.stat().st_size <= 0:
        raise ValueError(f"Manifest sha256 is empty: {ms}")


def _validate_zip_contains(zip_path: Path, expected_names: set[str]) -> None:
    with zipfile.ZipFile(zip_path, "r") as zf:
        names = set(zf.namelist())
    missing = sorted(expected_names - names)
    if missing:
        raise ValueError(f"ZIP missing expected entries: {missing}")


def run_ingest_smoke_workspace() -> int:
    """File-based connector smoke test (workspace).

    Drops a sample message into data/inbox/telegram/, runs the ingest router,
    and asserts outbox files were created.
    """

    project_root = _project_root()
    sys.path.insert(0, str(project_root))

    try:
        from src.ingest import run_ingest_once
    except Exception as e:
        print("ERROR: could not import src.ingest.run_ingest_once:", e)
        return 40

    inbox = (project_root / "data" / "inbox" / "telegram").resolve()
    outbox = (project_root / "data" / "outbox" / "telegram").resolve()
    inbox.mkdir(parents=True, exist_ok=True)
    outbox.mkdir(parents=True, exist_ok=True)

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    msg_stem = f"ingest_smoke_{stamp}"
    msg_path = inbox / f"{msg_stem}.txt"
    msg_text = "#CONTENT\nFROM: smoke\nSUBJECT: ingest smoke\n\nhello from ingest smoke\n"
    msg_path.write_text(msg_text, encoding="utf-8")

    outbox_msg_dir = outbox / msg_stem
    work_dir = (project_root / "output" / "ingest" / "telegram" / msg_stem).resolve()
    processed_path = (inbox / "_processed" / msg_path.name).resolve()

    try:
        if outbox_msg_dir.exists():
            shutil.rmtree(outbox_msg_dir)

        results = run_ingest_once(project_root=project_root, connectors=["telegram"], zip_enabled=True)
        if not results:
            print("ERROR: ingest returned no results")
            return 41

        # Expect at least one result for our message id
        match = [r for r in results if getattr(r, "message_id", "") == msg_stem]
        if not match:
            print("ERROR: ingest did not process expected message id:", msg_stem)
            return 41

        if not outbox_msg_dir.exists():
            print("ERROR: outbox message dir not created:", outbox_msg_dir)
            return 42

        response = outbox_msg_dir / "response.json"
        if not response.exists() or response.stat().st_size <= 0:
            print("ERROR: missing/empty outbox response:", response)
            return 42

        # Evidence for the outbox response
        try:
            _validate_manifest_files(response)
        except Exception as e:
            print("ERROR: outbox response manifest validation failed:", e)
            return 43

        # At least one automation artifact should have been copied
        copied_reports = list(outbox_msg_dir.glob("report_*.txt"))
        if not copied_reports:
            print("ERROR: expected at least one report_*.txt copied to outbox")
            return 44

        print("INGEST SMOKE: OK - outbox created:", outbox_msg_dir)
        return 0
    finally:
        # Cleanup to keep workspace tidy
        try:
            if outbox_msg_dir.exists():
                shutil.rmtree(outbox_msg_dir)
        except Exception:
            pass


def run_ingest_tagging_spec_v1_workspace() -> int:
    """Tagging Spec v1.0 tests (workspace).

    Verifies:
    - domain routing requires exactly one domain tag
    - #OUT:PDF produces a PDF artifact
    - #NEW appends a registry row
    - response manifest context includes tags/header/body_sha256/attachments
    """

    project_root = _project_root()
    sys.path.insert(0, str(project_root))

    try:
        from src.ingest import run_ingest_once
    except Exception as e:
        print("ERROR: could not import src.ingest.run_ingest_once:", e)
        return 50

    inbox = (project_root / "data" / "inbox" / "telegram").resolve()
    outbox = (project_root / "data" / "outbox" / "telegram").resolve()
    inbox.mkdir(parents=True, exist_ok=True)
    outbox.mkdir(parents=True, exist_ok=True)

    # Snapshot registry so we can restore workspace state.
    legal_reg = (project_root / "01_SYSTEM" / "registers" / "legal_cases.csv").resolve()
    legal_reg_bytes = legal_reg.read_bytes() if legal_reg.exists() else b""

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    msg_stem = f"tagging_v1_{stamp}"
    msg_path = inbox / f"{msg_stem}.txt"
    attach_path = inbox / f"{msg_stem}__attach_01.txt"
    msg_text = (
        "#LEGAL #NEW #OUT:PDF\n"
        "FROM: telegram\n"
        f"CASE_ID: {msg_stem}\n"
        "SUBJECT: tagging spec v1 pdf\n"
        "NOTES: created by tests\n"
        "\n"
        "hello legal world\n"
    )
    msg_path.write_text(msg_text, encoding="utf-8")
    attach_path.write_text("hello attachment\n", encoding="utf-8")

    outbox_msg_dir = outbox / msg_stem
    work_dir = (project_root / "output" / "ingest" / "telegram" / msg_stem).resolve()
    processed_path = (inbox / "_processed" / msg_path.name).resolve()

    try:
        if outbox_msg_dir.exists():
            shutil.rmtree(outbox_msg_dir)

        results = run_ingest_once(project_root=project_root, connectors=["telegram"], zip_enabled=True)
        match = [r for r in results if getattr(r, "message_id", "") == msg_stem]
        if not match:
            print("ERROR: tagging v1 ingest did not process expected message id:", msg_stem)
            return 51

        if not outbox_msg_dir.exists():
            print("ERROR: outbox message dir not created:", outbox_msg_dir)
            return 52

        response = outbox_msg_dir / "response.json"
        if not response.exists():
            print("ERROR: missing response.json:", response)
            return 52

        # PDF artifact should exist (OUT:PDF)
        pdfs = list(outbox_msg_dir.glob("*.pdf"))
        if not pdfs:
            print("ERROR: expected at least one PDF in outbox")
            return 53

        # Manifest context should include tags/header/body hash/attachments
        mj, _ms = _manifest_paths_for_primary(response)
        if not mj.exists():
            print("ERROR: response manifest json missing:", mj)
            return 54
        payload = json.loads(mj.read_text(encoding="utf-8"))
        ctx = payload.get("context") or {}
        if ctx.get("tagging_spec") != "v1.0":
            print("ERROR: manifest missing tagging_spec=v1.0")
            return 54
        if "tags" not in ctx or "header" not in ctx or "body_sha256" not in ctx or "attachments" not in ctx:
            print("ERROR: manifest context missing required keys")
            return 54
        if "LEGAL" not in [t.upper() for t in (ctx.get("tags") or [])]:
            print("ERROR: manifest context tags missing LEGAL")
            return 54

        attachments = ctx.get("attachments") or []
        if not any((a.get("name") == attach_path.name and a.get("exists") is True) for a in attachments):
            print("ERROR: expected attachment to be discovered and marked exists")
            return 54

        # Registry append for #NEW
        if not legal_reg.exists():
            print("ERROR: expected legal_cases.csv to exist:", legal_reg)
            return 55
        rows = [
            r
            for r in csv.DictReader(legal_reg.read_text(encoding="utf-8").splitlines())
            if r.get("id")
        ]
        if not rows:
            print("ERROR: expected at least one row in legal_cases.csv after #NEW")
            return 55
        if rows[-1].get("id") != msg_stem:
            print("ERROR: expected last registry row id to match CASE_ID")
            return 55
        if not rows[-1].get("artifact_path") or not rows[-1].get("source"):
            print("ERROR: expected registry row to include artifact_path and source")
            return 55
        if not rows[-1].get("created_at") or not rows[-1].get("updated_at"):
            print("ERROR: expected registry row to include created_at and updated_at")
            return 55

        print("TAGGING V1: OK")
        return 0
    finally:
        # Cleanup
        try:
            if outbox_msg_dir.exists():
                shutil.rmtree(outbox_msg_dir)
        except Exception:
            pass
        try:
            if work_dir.exists():
                shutil.rmtree(work_dir)
        except Exception:
            pass
        try:
            if processed_path.exists():
                processed_path.unlink()
        except Exception:
            pass
        try:
            if msg_path.exists():
                msg_path.unlink()
        except Exception:
            pass
        try:
            if attach_path.exists():
                attach_path.unlink()
        except Exception:
            pass
        try:
            if legal_reg.exists():
                legal_reg.write_bytes(legal_reg_bytes)
        except Exception:
            pass
        try:
            if work_dir.exists():
                shutil.rmtree(work_dir)
        except Exception:
            pass
        try:
            if processed_path.exists():
                processed_path.unlink()
        except Exception:
            pass
        try:
            if msg_path.exists():
                msg_path.unlink()
        except Exception:
            pass


def run_smoke_isolated() -> int:
    """Fast, isolated smoke test.

    Uses a temporary sandbox folder for I/O, calls run_automation directly, and validates:
    - report exists
    - report manifest exists
    - input manifest exists
    - zip contains report + both manifest pairs
    """
    sandbox_root = Path(tempfile.mkdtemp())
    try:
        workspace_root = _project_root()
        sys.path.insert(0, str(workspace_root))

        try:
            from src.automation import run_automation
        except Exception as e:
            print("ERROR: could not import src.automation.run_automation:", e)
            return 2

        data_dir = sandbox_root / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        input_file = data_dir / "input.txt"
        input_file.write_text("hello\nworld\n", encoding="utf-8")

        out_dir = sandbox_root / "output"
        out_dir.mkdir(parents=True, exist_ok=True)

        rc = run_automation(
            project_root=workspace_root,
            input_path_str=str(input_file),
            output_dir_str=str(out_dir),
            zip_enabled=True,
        )
        if rc != 0:
            print("ERROR: run_automation returned non-zero:", rc)
            return 2

        latest = _find_latest_report(out_dir)
        if not latest:
            print("ERROR: no report_*.txt files found in sandbox output/")
            return 3

        zip_path = latest.with_suffix(".zip")
        if not zip_path.exists():
            print("ERROR: expected zip not found:", zip_path)
            return 3
        if zip_path.stat().st_size <= 0:
            print("ERROR: zip exists but is empty:", zip_path)
            return 3

        try:
            _validate_report(latest)
            _validate_manifest_files(latest)
            _validate_manifest_files(input_file)
        except Exception as e:
            print("ERROR: validation failed:", e)
            return 4

        expected = {
            latest.name,
            f"{latest.stem}.manifest.json",
            f"{latest.stem}.manifest.sha256",
            f"{input_file.stem}.manifest.json",
            f"{input_file.stem}.manifest.sha256",
        }
        try:
            _validate_zip_contains(zip_path, expected)
        except Exception as e:
            print("ERROR: zip validation failed:", e)
            return 4

        print("SMOKE (isolated): OK - report created:", latest)
        return 0
    finally:
        try:
            shutil.rmtree(sandbox_root)
        except Exception:
            pass


def run_folder_smoke_workspace(out_dir: str) -> int:
    """Folder-input smoke (workspace).

    Creates a temp folder with multiple *.txt files and runs main.py against the folder input.
    """
    project_root = _project_root()
    main_py = project_root / "main.py"
    if not main_py.exists():
        print(f"ERROR: {main_py} not found")
        return 30

    tmp_in = Path(tempfile.mkdtemp())
    try:
        (tmp_in / "a.txt").write_text("a\n", encoding="utf-8")
        (tmp_in / "b.txt").write_text("b\n", encoding="utf-8")

        # Ensure out dir exists in workspace
        out_path = _as_path_under_root(out_dir, project_root).resolve()
        out_path.mkdir(parents=True, exist_ok=True)

        try:
            subprocess.run(
                [
                    sys.executable,
                    str(main_py),
                    "--input",
                    str(tmp_in),
                    "--out",
                    str(out_path),
                ],
                cwd=str(project_root),
                check=True,
            )
        except subprocess.CalledProcessError as e:
            print("ERROR: folder smoke (main.py) failed:", e)
            return 31

        latest = _find_latest_report(out_path)
        if not latest:
            print(f"ERROR: folder smoke did not produce report in {out_path}")
            return 32

        try:
            _validate_report(latest)
        except Exception as e:
            print("ERROR: folder smoke report validation failed:", e)
            print(latest.read_text(encoding="utf-8"))
            return 33

        try:
            _validate_manifest_files(latest)
        except Exception as e:
            print("ERROR: folder smoke manifest validation failed:", e)
            return 33

        try:
            _validate_manifest_files(tmp_in / "a.txt")
            _validate_manifest_files(tmp_in / "b.txt")
        except Exception as e:
            print("ERROR: folder smoke input manifest validation failed:", e)
            return 33

        print("FOLDER SMOKE (workspace): OK - latest report:", latest)
        return 0
    finally:
        try:
            shutil.rmtree(tmp_in)
        except Exception:
            pass


def run_negative_no_txt_workspace(out_dir: str) -> int:
    """Negative test: folder input with no *.txt should fail (non-zero)."""
    project_root = _project_root()
    main_py = project_root / "main.py"
    if not main_py.exists():
        print(f"ERROR: {main_py} not found")
        return 40

    empty_dir = Path(tempfile.mkdtemp())
    try:
        out_path = _as_path_under_root(out_dir, project_root).resolve()
        out_path.mkdir(parents=True, exist_ok=True)

        proc = subprocess.run(
            [sys.executable, str(main_py), "--input", str(empty_dir), "--out", str(out_path)],
            cwd=str(project_root),
        )
        if proc.returncode == 0:
            print("ERROR: expected non-zero exit code for folder with no *.txt files")
            return 41
        print("NEGATIVE (no txt): OK - non-zero exit code:", proc.returncode)
        return 0
    finally:
        try:
            shutil.rmtree(empty_dir)
        except Exception:
            pass


def run_e2e_workspace(input_path: str, out_dir: str) -> int:
    """E2E workspace test.

    Runs main.py (CLI surface) with --zip, then validates a report + matching zip exist in the requested out dir.
    """
    project_root = _project_root()
    main_py = project_root / "main.py"

    if not main_py.exists():
        print(f"ERROR: {main_py} not found")
        return 10

    try:
        subprocess.run(
            [
                sys.executable,
                str(main_py),
                "--input",
                input_path,
                "--out",
                out_dir,
                "--zip",
            ],
            check=True,
            cwd=str(project_root),
        )
    except subprocess.CalledProcessError as e:
        print("ERROR: running main.py failed:", e)
        return 11

    out_path = _as_path_under_root(out_dir, project_root).resolve()
    if not out_path.exists():
        print(f"ERROR: output directory not found after running main.py: {out_path}")
        return 12

    latest = _find_latest_report(out_path)
    if not latest:
        print(f"ERROR: no report_*.txt files found in {out_path}")
        return 13

    zip_path = latest.with_suffix(".zip")
    if not zip_path.exists():
        print(f"ERROR: expected zip not found next to latest report: {zip_path}")
        return 15
    if zip_path.stat().st_size <= 0:
        print(f"ERROR: zip exists but is empty: {zip_path}")
        return 16

    try:
        _validate_manifest_files(latest)
    except Exception as e:
        print("ERROR: manifest validation failed:", e)
        return 16

    resolved_input = _as_path_under_root(input_path, project_root).resolve()
    try:
        _validate_manifest_files(resolved_input)
    except Exception as e:
        print("ERROR: input manifest validation failed:", e)
        return 16

    expected = {
        latest.name,
        f"{latest.stem}.manifest.json",
        f"{latest.stem}.manifest.sha256",
        f"{resolved_input.stem}.manifest.json",
        f"{resolved_input.stem}.manifest.sha256",
    }
    try:
        _validate_zip_contains(zip_path, expected)
    except Exception as e:
        print("ERROR: zip validation failed:", e)
        return 16

    try:
        _validate_report(latest)
    except Exception as e:
        print("ERROR: report validation failed:", e)
        print(latest.read_text(encoding="utf-8"))
        return 14

    print("E2E (workspace): OK - latest report:", latest)
    return 0


def run_pdf_smoke() -> int:
    """PDF smoke test.

    Generates one PDF per template into a temporary output directory and asserts:
    - file exists
    - file size > 0
    """
    project_root = _project_root()
    generator = project_root / "src" / "vo3lkr_template_pdf.py"
    if not generator.exists():
        print(f"ERROR: PDF generator not found: {generator}")
        return 20

    out_dir = Path(tempfile.mkdtemp())
    try:
        # Discover templates:
        # - templates/*.json OR flat *.json in repo root (excluding report artifacts)
        tpl_dir = project_root / "templates"
        template_names: list[str] = []
        if tpl_dir.exists():
            template_names = sorted([p.stem for p in tpl_dir.glob("*.json")])
        else:
            template_names = sorted(
                [
                    p.stem
                    for p in project_root.glob("*.json")
                    if p.is_file() and not p.name.startswith("report_")
                ]
            )
        if not template_names:
            print("ERROR: no JSON templates found (expected templates/*.json or *.json in repo root)")
            return 21

        templates = template_names
        for tpl in templates:
            before = set(out_dir.glob("*.pdf"))
            try:
                subprocess.run(
                    [
                        sys.executable,
                        str(generator),
                        "--template",
                        tpl,
                        "--out",
                        str(out_dir),
                    ],
                    check=True,
                    cwd=str(project_root),
                )
            except subprocess.CalledProcessError as e:
                print("ERROR: PDF generation failed:", e)
                return 21

            after = set(out_dir.glob("*.pdf"))
            created = sorted(after - before)
            if not created:
                print(f"ERROR: no PDF created for template '{tpl}' in {out_dir}")
                return 22

            newest = max(created, key=lambda p: p.stat().st_mtime)
            if newest.stat().st_size <= 0:
                print(f"ERROR: created PDF is empty for template '{tpl}': {newest}")
                return 23

            try:
                _validate_manifest_files(newest)
            except Exception as e:
                print(f"ERROR: PDF manifest validation failed for template '{tpl}':", e)
                return 24

            try:
                # Template input manifests are written into the PDF out dir using the template stem.
                # Pass a fake primary with the right stem so the manifest filenames match.
                _validate_manifest_files(out_dir / f"{tpl}.json")
            except Exception as e:
                print(f"ERROR: PDF input manifest validation failed for template '{tpl}':", e)
                return 24

        print("PDF SMOKE: OK - PDFs created in:", out_dir)
        return 0
    finally:
        try:
            shutil.rmtree(out_dir)
        except Exception:
            pass


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="tests/run.py", description="Vo3lk3r consolidated smoke + E2E test runner")
    p.add_argument("--mode", choices=["smoke", "e2e", "pdf", "all"], default="all")
    p.add_argument("--input", default="data/input.txt")
    p.add_argument("--out", default="output")
    return p


def main() -> int:
    args = build_parser().parse_args()

    _ensure_pdf_deps_or_reexec(args.mode)

    if args.mode in ("smoke", "all"):
        rc = run_smoke_isolated()
        if rc != 0:
            return rc
        # Add folder+negative coverage to smoke gate (workspace)
        rc = run_folder_smoke_workspace(out_dir=args.out)
        if rc != 0:
            return rc
        rc = run_negative_no_txt_workspace(out_dir=args.out)
        if rc != 0:
            return rc
        rc = run_ingest_smoke_workspace()
        if rc != 0:
            return rc
        rc = run_ingest_tagging_spec_v1_workspace()
        if rc != 0:
            return rc

    if args.mode in ("e2e", "all"):
        rc = run_e2e_workspace(input_path=args.input, out_dir=args.out)
        if rc != 0:
            return rc

    if args.mode in ("pdf", "all"):
        rc = run_pdf_smoke()
        if rc != 0:
            return rc

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
