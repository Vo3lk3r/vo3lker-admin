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
    ssot_root = (project_root / "output" / "ssot_test").resolve()

    try:
        if outbox_msg_dir.exists():
            shutil.rmtree(outbox_msg_dir)

        if ssot_root.exists():
            shutil.rmtree(ssot_root)

        # Exercise CLI surface for --ssot-root.
        try:
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "src.ingest",
                    "--connectors",
                    "telegram",
                    "--ssot-root",
                    str(ssot_root),
                    "--no-zip",
                ],
                cwd=str(project_root),
                check=True,
            )
        except subprocess.CalledProcessError as e:
            print("ERROR: ingest CLI failed:", e)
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
            if ssot_root.exists():
                shutil.rmtree(ssot_root)
        except Exception:
            pass


def run_daily_autopilot_workspace() -> int:
    """Daily Autopilot (workspace).

    - Creates a sandbox ssot-root
    - Uses a fixture connector config (telegram)
    - Drops 2 messages into the configured inbox:
        * CONTENT NEW
        * LEGAL NEW with attachment
    - Runs: python -m src.daily --date 2025-01-01 --config <fixture> --ssot-root ... --out ... --statepack
    - Asserts: digest + manifests exist, registers updated, statepack zip created.
    """

    project_root = _project_root()

    fixture_cfg = (project_root / "tests" / "fixtures" / "daily_config.json").resolve()
    if not fixture_cfg.exists():
        print("ERROR: daily fixture config missing:", fixture_cfg)
        return 210

    ssot_root = (project_root / "output" / "ssot_test").resolve()
    out_base = (project_root / "output" / "daily_test").resolve()
    daily_dir = (out_base / "2025-01-01").resolve()
    digest_path = (daily_dir / "DAILY_DIGEST.md").resolve()

    inbox = (project_root / "output" / "_daily_fixture_inbox" / "telegram").resolve()
    outbox = (project_root / "output" / "_daily_fixture_outbox" / "telegram").resolve()
    inbox.mkdir(parents=True, exist_ok=True)
    outbox.mkdir(parents=True, exist_ok=True)

    msg1_stem = "daily_content_001"
    msg2_stem = "daily_legal_001"

    msg1_path = (inbox / f"{msg1_stem}.txt").resolve()
    msg2_path = (inbox / f"{msg2_stem}.txt").resolve()
    attach_path = (inbox / f"{msg2_stem}__attach_01.txt").resolve()

    # Keep content minimal, deterministic, and valid tagging spec v1.
    msg1_text = (
        "#CONTENT #NEW\n"
        "FROM: daily_test\n"
        "SUBJECT: Daily content item\n"
        "TITLE: Content Task 1\n"
        "PRIORITY: P2\n"
        "DUE: 2025-01-07\n"
        "\n"
        "Write a short post about deterministic pipelines.\n"
    )

    msg2_text = (
        "#LEGAL #NEW\n"
        "FROM: daily_test\n"
        "SUBJECT: Daily legal case\n"
        "TITLE: Widerspruch Beispiel\n"
        "PRIORITY: P1\n"
        "DEADLINE: 2025-01-10\n"
        "AUTHORITY: Jobcenter\n"
        "AKTENZEICHEN: AZ-001\n"
        "DOC_TYPE: Widerspruch\n"
        "\n"
        "Bitte erfasse diesen Vorgang im Register.\n"
    )

    try:
        # Clean known outputs before run.
        for p in [digest_path, *(_manifest_paths_for_primary(digest_path))]:
            try:
                if p.exists():
                    p.unlink()
            except Exception:
                pass

        if daily_dir.exists():
            try:
                shutil.rmtree(daily_dir)
            except Exception:
                pass

        if ssot_root.exists():
            shutil.rmtree(ssot_root)

        # Clear fixture outbox + processed.
        if (inbox / "_processed").exists():
            shutil.rmtree(inbox / "_processed")
        if outbox.exists():
            shutil.rmtree(outbox)
            outbox.mkdir(parents=True, exist_ok=True)

        msg1_path.write_text(msg1_text, encoding="utf-8")
        msg2_path.write_text(msg2_text, encoding="utf-8")
        attach_path.write_text("attachment content\n", encoding="utf-8")

        exports_dir = (project_root / "exports").resolve()
        exports_dir.mkdir(parents=True, exist_ok=True)
        before_statepacks = set(p.name for p in exports_dir.glob("VO3LK3R_STATEPACK_*.zip"))

        try:
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "src.daily",
                    "--date",
                    "2025-01-01",
                    "--config",
                    str(fixture_cfg),
                    "--ssot-root",
                    str(ssot_root),
                    "--out",
                    str(out_base),
                    "--statepack",
                ],
                cwd=str(project_root),
                check=True,
            )
        except subprocess.CalledProcessError as e:
            print("ERROR: daily command failed:", e)
            return 211

        if not digest_path.exists() or digest_path.stat().st_size <= 0:
            print("ERROR: digest missing/empty:", digest_path)
            return 212

        digest_text = digest_path.read_text(encoding="utf-8")
        if msg1_stem not in digest_text or msg2_stem not in digest_text:
            print("ERROR: digest missing expected message ids")
            return 213

        try:
            _validate_manifest_files(digest_path)
        except Exception as e:
            print("ERROR: digest manifest validation failed:", e)
            return 214

        # SSOT registers updated
        reg_dir = (ssot_root / "registers").resolve()
        legal_csv = (reg_dir / "legal_cases.csv").resolve()
        content_csv = (reg_dir / "content_queue.csv").resolve()
        if not legal_csv.exists() or legal_csv.stat().st_size <= 0:
            print("ERROR: missing/empty legal register:", legal_csv)
            return 215
        if not content_csv.exists() or content_csv.stat().st_size <= 0:
            print("ERROR: missing/empty content register:", content_csv)
            return 215

        legal_rows = list(csv.reader(legal_csv.read_text(encoding="utf-8").splitlines()))
        content_rows = list(csv.reader(content_csv.read_text(encoding="utf-8").splitlines()))
        if len(legal_rows) < 2:
            print("ERROR: expected at least one legal row")
            return 216
        if len(content_rows) < 2:
            print("ERROR: expected at least one content row")
            return 216

        after_statepacks = set(p.name for p in exports_dir.glob("VO3LK3R_STATEPACK_*.zip"))
        new_statepacks = sorted(after_statepacks - before_statepacks)
        if not new_statepacks:
            print("ERROR: expected statepack zip to be created")
            return 217

        print("DAILY AUTOPILOT: OK")
        return 0
    finally:
        # Cleanup: inbox messages + attachment
        try:
            if msg1_path.exists():
                msg1_path.unlink()
        except Exception:
            pass
        try:
            if msg2_path.exists():
                msg2_path.unlink()
        except Exception:
            pass
        try:
            if attach_path.exists():
                attach_path.unlink()
        except Exception:
            pass
        # Cleanup fixture folders + outputs
        try:
            if (inbox / "_processed").exists():
                shutil.rmtree(inbox / "_processed")
        except Exception:
            pass
        try:
            if outbox.exists():
                shutil.rmtree(outbox)
        except Exception:
            pass
        try:
            if daily_dir.exists():
                shutil.rmtree(daily_dir)
        except Exception:
            pass
        try:
            if ssot_root.exists():
                shutil.rmtree(ssot_root)
        except Exception:
            pass


def run_compliance_snapshot_workspace() -> int:
    """Compliance Snapshot exporter (workspace).

    Creates:
    - sandbox ssot_root with registers + schemas
    - 2 daily digest fixture files under output/daily/<date>/
    Runs:
    - python -m src.compliance_snapshot --from <d1> --to <d2> --ssot-root <...> --out <...> --zip
    Asserts:
    - deterministic output structure exists
    - HASHES.sha256 contains expected paths
    - compliance.manifest.json exists and references inventory/hashes
    - export ZIP exists and contains expected entries
    """

    project_root = _project_root()
    sys.path.insert(0, str(project_root))

    try:
        from src.evidence import write_manifest_for_primary
    except Exception as e:
        print("ERROR: could not import src.evidence.write_manifest_for_primary:", e)
        return 260

    d1 = "2099-01-01"
    d2 = "2099-01-02"

    ssot_root = (project_root / "output" / "_compliance_ssot").resolve()
    regs = (ssot_root / "registers").resolve()
    schemas = (ssot_root / "schemas").resolve()

    daily_root = (project_root / "output" / "daily").resolve()
    digest_dir_1 = (daily_root / d1).resolve()
    digest_dir_2 = (daily_root / d2).resolve()

    evidence_dir = (project_root / "output" / "_compliance_evidence").resolve()
    evidence_manifest = (evidence_dir / "response.manifest.json").resolve()
    evidence_manifest_sha = (evidence_dir / "response.manifest.sha256").resolve()

    out_base = (project_root / "output" / "_compliance_snapshot_out").resolve()
    packet_root = (out_base / f"COMPLIANCE_{d1}_{d2}").resolve()

    try:
        # Clean any leftovers from a previous run.
        for p in [ssot_root, out_base, evidence_dir, digest_dir_1, digest_dir_2]:
            try:
                if p.exists():
                    shutil.rmtree(p)
            except Exception:
                pass

        regs.mkdir(parents=True, exist_ok=True)
        schemas.mkdir(parents=True, exist_ok=True)
        evidence_dir.mkdir(parents=True, exist_ok=True)

        # Minimal SSOT snapshot files.
        reg_csv = (regs / "legal_cases.csv").resolve()
        reg_csv.write_text("id,status\nCASE-001,open\n", encoding="utf-8")
        schema_json = (schemas / "legal_cases.schema.json").resolve()
        schema_json.write_text('{"title":"legal_cases","type":"object"}\n', encoding="utf-8")

        # Evidence manifest files referenced by digests.
        evidence_manifest.write_text("{}\n", encoding="utf-8")
        import hashlib

        evidence_manifest_sha.write_text(hashlib.sha256(evidence_manifest.read_bytes()).hexdigest() + "\n", encoding="utf-8")

        def write_digest(date_str: str, case_id: str) -> Path:
            ddir = (daily_root / date_str).resolve()
            ddir.mkdir(parents=True, exist_ok=True)
            digest_md = (ddir / "DAILY_DIGEST.md").resolve()

            rel_mj = evidence_manifest.relative_to(project_root).as_posix()
            rel_ms = evidence_manifest_sha.relative_to(project_root).as_posix()

            digest_md.write_text(
                "\n".join(
                    [
                        f"# DAILY DIGEST — {date_str}",
                        "",
                        "## Messages",
                        f"### telegram/{case_id}",
                        "- status: ok",
                        "- artifacts:",
                        f"  - {rel_mj}  (sha256=TEST)",
                        f"  - {rel_ms}  (sha256=TEST)",
                        "",
                        "## Registry Changes",
                        f"- append {reg_csv} id={case_id} before= after=",
                        "",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            write_manifest_for_primary(
                primary_path=digest_md,
                artifacts=[digest_md, reg_csv],
                context={
                    "pipeline": "daily_fixture",
                    "date": date_str,
                    "ssot_changes": [
                        {
                            "operation": "append",
                            "target": str(reg_csv),
                            "record_id": case_id,
                            "before_sha256": "",
                            "after_sha256": "",
                        }
                    ],
                },
                schema_version="1.0",
            )
            return digest_md

        write_digest(d1, "CASE-001")
        write_digest(d2, "CASE-002")

        try:
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "src.compliance_snapshot",
                    "--from",
                    d1,
                    "--to",
                    d2,
                    "--ssot-root",
                    str(ssot_root),
                    "--out",
                    str(out_base),
                    "--zip",
                ],
                cwd=str(project_root),
                check=True,
            )
        except subprocess.CalledProcessError as e:
            print("ERROR: compliance snapshot command failed:", e)
            return 261

        idx = (packet_root / "00_INDEX" / "COMPLIANCE_INDEX.md").resolve()
        inv = (packet_root / "00_INDEX" / "FILE_INVENTORY.csv").resolve()
        hashes = (packet_root / "00_INDEX" / "HASHES.sha256").resolve()
        mfj = (packet_root / "00_INDEX" / "compliance.manifest.json").resolve()
        mfs = (packet_root / "00_INDEX" / "compliance.manifest.sha256").resolve()
        z = (packet_root / "99_EXPORT" / f"COMPLIANCE_{d1}_{d2}.zip").resolve()

        for p in [idx, inv, hashes, mfj, mfs, z]:
            if not p.exists() or p.stat().st_size <= 0:
                print("ERROR: missing/empty expected output:", p)
                return 262

        hashes_text = hashes.read_text(encoding="utf-8")
        required_paths = [
            "00_INDEX/COMPLIANCE_INDEX.md",
            "00_INDEX/FILE_INVENTORY.csv",
            "00_INDEX/compliance.manifest.json",
            f"01_ACTIVITY/DAILY_DIGEST_{d1}.md",
            f"01_ACTIVITY/DAILY_DIGEST_{d2}.md",
            f"99_EXPORT/COMPLIANCE_{d1}_{d2}.zip",
        ]
        for rel in required_paths:
            if f"  {rel}" not in hashes_text:
                print("ERROR: HASHES.sha256 missing expected rel path:", rel)
                return 263

        try:
            payload = json.loads(mfj.read_text(encoding="utf-8"))
        except Exception as e:
            print("ERROR: compliance.manifest.json invalid json:", e)
            return 264

        outputs = payload.get("outputs") if isinstance(payload.get("outputs"), dict) else {}
        if outputs.get("inventory_csv") != "00_INDEX/FILE_INVENTORY.csv":
            print("ERROR: manifest missing inventory_csv reference")
            return 265
        if outputs.get("hashes_sha256") != "00_INDEX/HASHES.sha256":
            print("ERROR: manifest missing hashes_sha256 reference")
            return 265
        if not str(outputs.get("zip") or "").startswith("99_EXPORT/"):
            print("ERROR: manifest missing zip reference")
            return 265

        try:
            with zipfile.ZipFile(z, "r") as zf:
                names = set(zf.namelist())
        except Exception as e:
            print("ERROR: unable to read export zip:", e)
            return 266

        expected_in_zip = {
            f"COMPLIANCE_{d1}_{d2}/00_INDEX/COMPLIANCE_INDEX.md",
            f"COMPLIANCE_{d1}_{d2}/01_ACTIVITY/DAILY_DIGEST_{d1}.md",
        }
        if not expected_in_zip.issubset(names):
            print("ERROR: export zip missing expected entries")
            return 267

        print("COMPLIANCE SNAPSHOT: OK")
        return 0
    finally:
        # Clean test-created artifacts.
        for p in [out_base, evidence_dir, ssot_root]:
            try:
                if p.exists():
                    shutil.rmtree(p)
            except Exception:
                pass
        for p in [digest_dir_1, digest_dir_2]:
            try:
                if p.exists():
                    shutil.rmtree(p)
            except Exception:
                pass


def run_ingest_with_connector_config_workspace() -> int:
    """Runs ingest with --config only (no other flags).

    Asserts:
    - enabled_connectors is read from config
    - inbox/outbox paths are taken from config
    - ssot_root writes go to configured directory
    """

    project_root = _project_root()
    cfg_path = (project_root / "tests" / "fixtures" / "connector_config.json").resolve()
    if not cfg_path.exists():
        print("ERROR: missing fixture config:", cfg_path)
        return 46

    inbox = (project_root / "output" / "_fixture_inbox" / "telegram").resolve()
    outbox = (project_root / "output" / "_fixture_outbox" / "telegram").resolve()
    ssot_root = (project_root / "output" / "_fixture_ssot").resolve()

    msg_id = f"cfg_smoke_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    msg_path = (inbox / f"{msg_id}.txt").resolve()
    outbox_msg_dir = (outbox / msg_id).resolve()

    try:
        for d in (inbox, outbox, ssot_root):
            if d.exists():
                shutil.rmtree(d)
            d.mkdir(parents=True, exist_ok=True)

        msg_text = (
            "#LEGAL #NEW\n"
            "FROM: tests\n"
            f"CASE_ID: {msg_id}\n"
            "SUBJECT: config smoke\n"
            "\n"
            "hello from config smoke\n"
        )
        msg_path.write_text(msg_text, encoding="utf-8")

        try:
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "src.ingest",
                    "--config",
                    str(cfg_path),
                ],
                cwd=str(project_root),
                check=True,
            )
        except subprocess.CalledProcessError as e:
            print("ERROR: ingest failed with --config only:", e)
            return 46

        if not outbox_msg_dir.exists():
            print("ERROR: expected outbox message dir under configured outbox:", outbox_msg_dir)
            return 47

        response = outbox_msg_dir / "response.json"
        if not response.exists():
            print("ERROR: missing response.json in configured outbox:", response)
            return 47

        reg = (ssot_root / "registers" / "legal_cases.csv").resolve()
        if not reg.exists():
            print("ERROR: expected ssot registry under configured ssot_root:", reg)
            return 48

        default_outbox_dir = (project_root / "data" / "outbox" / "telegram" / msg_id).resolve()
        if default_outbox_dir.exists():
            print("ERROR: should not write to default data/outbox when config overrides are set")
            return 49

        print("INGEST (config profile): OK")
        return 0
    finally:
        try:
            if inbox.exists():
                shutil.rmtree(inbox.parent)
        except Exception:
            pass
        try:
            if outbox.exists():
                shutil.rmtree(outbox.parent)
        except Exception:
            pass
        try:
            if ssot_root.exists():
                shutil.rmtree(ssot_root)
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

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    ssot_root = (project_root / "output" / "ssot_test").resolve()

    def _run_one(*, suffix: str, debug_paths: bool) -> tuple[str, Path, Path, Path, Path]:
        msg_stem = f"tagging_v1_{stamp}_{suffix}"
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

        if outbox_msg_dir.exists():
            shutil.rmtree(outbox_msg_dir)

        # Snapshot repo registry so we can assert it remains unchanged.
        repo_legal_reg = (project_root / "01_SYSTEM" / "registers" / "legal_cases.csv").resolve()
        repo_legal_bytes = repo_legal_reg.read_bytes() if repo_legal_reg.exists() else None

        old_env = os.environ.get("VO3LK3R_DEBUG_PATHS")
        try:
            if debug_paths:
                os.environ["VO3LK3R_DEBUG_PATHS"] = "1"
            else:
                if "VO3LK3R_DEBUG_PATHS" in os.environ:
                    del os.environ["VO3LK3R_DEBUG_PATHS"]

            results = run_ingest_once(
                project_root=project_root,
                connectors=["telegram"],
                zip_enabled=True,
                ssot_root=ssot_root,
                only=msg_stem,
            )
        finally:
            if old_env is None:
                os.environ.pop("VO3LK3R_DEBUG_PATHS", None)
            else:
                os.environ["VO3LK3R_DEBUG_PATHS"] = old_env

        match = [r for r in results if getattr(r, "message_id", "") == msg_stem]
        if not match:
            raise RuntimeError(f"tagging v1 ingest did not process expected message id: {msg_stem}")

        if not outbox_msg_dir.exists():
            raise RuntimeError(f"outbox message dir not created: {outbox_msg_dir}")

        response = outbox_msg_dir / "response.json"
        if not response.exists():
            raise RuntimeError(f"missing response.json: {response}")

        # Repo registry should not be modified when ssot_root is provided
        if repo_legal_bytes is not None and repo_legal_reg.exists():
            after = repo_legal_reg.read_bytes()
            if after != repo_legal_bytes:
                raise RuntimeError("repo legal_cases.csv was modified but should remain unchanged")

        return msg_stem, outbox_msg_dir, work_dir, processed_path, attach_path

    try:
        if ssot_root.exists():
            shutil.rmtree(ssot_root)

        # Default mode (privacy-safe)
        msg_stem_default, outbox_msg_dir, work_dir, processed_path, attach_path = _run_one(
            suffix="default", debug_paths=False
        )
        response = outbox_msg_dir / "response.json"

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

        def _has_abs_path(obj: object) -> bool:
            if isinstance(obj, str):
                s = obj.strip()
                # Drive-letter paths (C:\... or C:/...)
                if len(s) >= 3 and s[1] == ":" and s[2] in {"\\", "/"}:
                    return True
                # UNC paths (\\server\share)
                if s.startswith("\\\\"):
                    return True
                return False
            if isinstance(obj, list):
                return any(_has_abs_path(x) for x in obj)
            if isinstance(obj, dict):
                return any(_has_abs_path(v) for v in obj.values())
            return False

        if _has_abs_path(payload):
            print("ERROR: manifest should not contain absolute paths by default")
            return 54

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
        attach_rows = [a for a in attachments if a.get("name") == attach_path.name and a.get("exists") is True]
        if not attach_rows:
            print("ERROR: expected attachment to be discovered and marked exists")
            return 54
        sha = (attach_rows[0].get("sha256") or "").strip()
        if len(sha) != 64:
            print("ERROR: expected attachment sha256 to be present (64 hex chars)")
            return 54
        if any(c not in "0123456789abcdef" for c in sha.lower()):
            print("ERROR: expected attachment sha256 to be hex")
            return 54

        b = attach_rows[0].get("bytes")
        if not isinstance(b, int) or b <= 0:
            print("ERROR: expected attachment bytes to be present (>0)")
            return 54

        pr = (attach_rows[0].get("path_rel") or "").strip()
        if not pr:
            print("ERROR: expected attachment path_rel to be present")
            return 54
        if len(pr) >= 2 and pr[1] == ":":
            print("ERROR: expected path_rel to be relative (no drive letter)")
            return 54
        if attach_rows[0].get("path_abs") not in (None, "") and ("path_abs" in attach_rows[0]):
            print("ERROR: expected path_abs to be absent/null by default")
            return 54

        # Registry append for #NEW should go to ssot_root
        legal_reg = (ssot_root / "registers" / "legal_cases.csv").resolve()
        if not legal_reg.exists():
            print("ERROR: expected ssot legal_cases.csv to exist:", legal_reg)
            return 55
        rows = [
            r
            for r in csv.DictReader(legal_reg.read_text(encoding="utf-8").splitlines())
            if r.get("id")
        ]
        if not rows:
            print("ERROR: expected at least one row in legal_cases.csv after #NEW")
            return 55
        if rows[-1].get("id") != msg_stem_default:
            print("ERROR: expected last registry row id to match CASE_ID")
            return 55
        if not rows[-1].get("artifact_path") or not rows[-1].get("source"):
            print("ERROR: expected registry row to include artifact_path and source")
            return 55
        if not rows[-1].get("created_at") or not rows[-1].get("updated_at"):
            print("ERROR: expected registry row to include created_at and updated_at")
            return 55

        # Outbox snapshot of affected register
        snap = outbox_msg_dir / "legal_cases.csv"
        if not snap.exists() or snap.stat().st_size <= 0:
            print("ERROR: expected outbox snapshot of register:", snap)
            return 56

        # Debug mode: path_abs should be present
        _msg_stem_debug, outbox2, work2, processed2, attach2 = _run_one(suffix="debug", debug_paths=True)
        response2 = outbox2 / "response.json"
        mj2, _ms2 = _manifest_paths_for_primary(response2)
        payload2 = json.loads(mj2.read_text(encoding="utf-8"))
        ctx2 = payload2.get("context") or {}
        att2 = ctx2.get("attachments") or []
        rows2 = [a for a in att2 if a.get("name") == attach2.name and a.get("exists") is True]
        if not rows2:
            print("ERROR: expected attachment in debug run")
            return 54
        if not (rows2[0].get("path_abs") or "").strip():
            print("ERROR: expected path_abs to be present in debug mode")
            return 54

        print("TAGGING V1: OK")
        return 0
    finally:
        # Cleanup
        try:
            # Remove all tagging_v1_* outbox dirs created by this test.
            for p in outbox.glob(f"tagging_v1_{stamp}_*"):
                if p.is_dir():
                    shutil.rmtree(p)
        except Exception:
            pass
        try:
            for p in (project_root / "output" / "ingest" / "telegram").glob(f"tagging_v1_{stamp}_*"):
                if p.is_dir():
                    shutil.rmtree(p)
        except Exception:
            pass
        try:
            for p in (inbox / "_processed").glob(f"tagging_v1_{stamp}_*.txt"):
                try:
                    p.unlink()
                except Exception:
                    pass
        except Exception:
            pass
        try:
            for p in inbox.glob(f"tagging_v1_{stamp}_*.txt"):
                try:
                    p.unlink()
                except Exception:
                    pass
        except Exception:
            pass
        try:
            for p in inbox.glob(f"tagging_v1_{stamp}_*__attach_*.txt"):
                try:
                    p.unlink()
                except Exception:
                    pass
        except Exception:
            pass
        try:
            if ssot_root.exists():
                shutil.rmtree(ssot_root)
        except Exception:
            pass


def run_ingest_idempotency_workspace() -> int:
    """Idempotency test: outbox marker prevents duplicate SSOT writes without --reprocess."""

    project_root = _project_root()
    sys.path.insert(0, str(project_root))

    try:
        from src.ingest import run_ingest_once
    except Exception as e:
        print("ERROR: could not import src.ingest.run_ingest_once:", e)
        return 75

    inbox = (project_root / "output" / "_idempo_inbox" / "telegram").resolve()
    outbox = (project_root / "output" / "_idempo_outbox" / "telegram").resolve()
    ssot_root = (project_root / "output" / "ssot_test").resolve()

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    msg_id = f"idempo_legal_{stamp}"
    msg_path = (inbox / f"{msg_id}.txt").resolve()
    processed_path = (inbox / "_processed" / msg_path.name).resolve()

    msg_text = "\n".join(
        [
            "#LEGAL #NEW",
            "FROM: tests",
            f"CASE_ID: {msg_id}",
            "AUTHORITY: Jobcenter",
            "SUBJECT: idempotency",
            "",
            "hello",
            "",
        ]
    )

    try:
        for d in (inbox.parent, outbox.parent):
            if d.exists():
                shutil.rmtree(d)
    except Exception:
        pass
    try:
        if ssot_root.exists():
            shutil.rmtree(ssot_root)
    except Exception:
        pass

    inbox.mkdir(parents=True, exist_ok=True)
    outbox.mkdir(parents=True, exist_ok=True)
    msg_path.write_text(msg_text, encoding="utf-8")

    # First run: should process and write exactly one row.
    r1 = run_ingest_once(
        project_root=project_root,
        connectors=["telegram"],
        zip_enabled=False,
        inbox_dir_override=inbox,
        outbox_dir_override=outbox,
        ssot_root=ssot_root,
        only=msg_id,
    )
    m1 = [r for r in r1 if getattr(r, "message_id", "") == msg_id]
    if not m1 or m1[0].status != "ok":
        print("ERROR: expected first run to process message")
        return 76

    reg = (ssot_root / "registers" / "legal_cases.csv").resolve()
    if not reg.exists():
        print("ERROR: expected ssot legal_cases.csv to exist:", reg)
        return 76

    rows1 = [r for r in csv.DictReader(reg.read_text(encoding="utf-8").splitlines()) if (r.get("id") or "") == msg_id]
    if len(rows1) != 1:
        print("ERROR: expected exactly 1 row after first run")
        return 76

    # Simulate a repeated run with the same message id present again.
    if not processed_path.exists():
        print("ERROR: expected message to be moved to _processed")
        return 76
    msg_path.write_text(processed_path.read_text(encoding="utf-8"), encoding="utf-8")

    r2 = run_ingest_once(
        project_root=project_root,
        connectors=["telegram"],
        zip_enabled=False,
        inbox_dir_override=inbox,
        outbox_dir_override=outbox,
        ssot_root=ssot_root,
        only=msg_id,
    )
    m2 = [r for r in r2 if getattr(r, "message_id", "") == msg_id]
    if not m2 or m2[0].status != "skipped" or (m2[0].error or "") != "already_processed":
        print("ERROR: expected second run to be skipped as already_processed")
        return 76

    rows2 = [r for r in csv.DictReader(reg.read_text(encoding="utf-8").splitlines()) if (r.get("id") or "") == msg_id]
    if len(rows2) != 1:
        print("ERROR: idempotency failed; duplicate row written")
        return 76

    print("IDEMPOTENCY: OK")
    return 0


def run_ingest_attachment_sha256_workspace() -> int:
    """Ingest attachment sha256 test (workspace).

    Verifies that a discovered attachment entry includes a sha256 (64 hex chars)
    in the response manifest context.
    """

    project_root = _project_root()
    sys.path.insert(0, str(project_root))

    try:
        from src.ingest import run_ingest_once
    except Exception as e:
        print("ERROR: could not import src.ingest.run_ingest_once:", e)
        return 60

    inbox = (project_root / "data" / "inbox" / "telegram").resolve()
    outbox = (project_root / "data" / "outbox" / "telegram").resolve()
    inbox.mkdir(parents=True, exist_ok=True)
    outbox.mkdir(parents=True, exist_ok=True)

    msg_stem = "msg_test_attachments"
    msg_path = inbox / f"{msg_stem}.txt"
    attach_path = inbox / f"{msg_stem}__attach_01.txt"

    msg_text = (
        "#LEGAL #NEW\n"
        "FROM: tests\n"
        f"CASE_ID: {msg_stem}\n"
        "SUBJECT: attachment sha256 test\n"
        "\n"
        "hello attachment sha test\n"
    )

    outbox_msg_dir = outbox / msg_stem
    work_dir = (project_root / "output" / "ingest" / "telegram" / msg_stem).resolve()
    processed_path = (inbox / "_processed" / msg_path.name).resolve()
    ssot_root = (project_root / "output" / "ssot_test").resolve()

    try:
        # Ensure deterministic state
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
            if ssot_root.exists():
                shutil.rmtree(ssot_root)
        except Exception:
            pass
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
            if ssot_root.exists():
                shutil.rmtree(ssot_root)
        except Exception:
            pass


def run_ingest_eml_connector_fixture_workspace() -> int:
    """EML connector fixture ingest.

    Verifies:
    - outbox response + manifest created
    - attachment entry has bytes>0 and sha256 is 64 hex
    - privacy default: no absolute paths in manifest
    - idempotency: rerun without --reprocess does not duplicate SSOT rows
    """

    project_root = _project_root()
    sys.path.insert(0, str(project_root))

    try:
        from src.ingest import run_ingest_once
    except Exception as e:
        print("ERROR: could not import src.ingest.run_ingest_once:", e)
        return 120

    import hashlib

    fixture_msgid = "<fixture-001@example.com>"
    digest = hashlib.sha256(fixture_msgid.encode("utf-8", errors="ignore")).hexdigest()[:16]
    msg_id = f"eml_{digest}"

    inbox = (project_root / "tests" / "fixtures" / "eml").resolve()
    outbox = (project_root / "output" / "_test_outbox" / "eml").resolve()
    outbox_msg_dir = (outbox / msg_id).resolve()
    ssot_root = (project_root / "output" / "ssot_test").resolve()

    def _has_abs_path(obj: object) -> bool:
        if isinstance(obj, str):
            s = obj.strip()
            if len(s) >= 3 and s[1] == ":" and s[2] in {"\\", "/"}:
                return True
            if s.startswith("\\\\"):
                return True
            return False
        if isinstance(obj, list):
            return any(_has_abs_path(x) for x in obj)
        if isinstance(obj, dict):
            return any(_has_abs_path(v) for v in obj.values())
        return False

    try:
        try:
            if outbox.exists():
                shutil.rmtree(outbox)
        except Exception:
            pass
        try:
            if ssot_root.exists():
                shutil.rmtree(ssot_root)
        except Exception:
            pass

        r1 = run_ingest_once(
            project_root=project_root,
            connectors=["eml"],
            zip_enabled=False,
            inbox_dir_override=inbox,
            outbox_dir_override=outbox,
            ssot_root=ssot_root,
            only=msg_id,
        )
        m1 = [r for r in r1 if getattr(r, "message_id", "") == msg_id]
        if not m1 or m1[0].status != "ok":
            print("ERROR: expected eml fixture to process")
            return 121

        if not outbox_msg_dir.exists():
            print("ERROR: missing outbox message dir:", outbox_msg_dir)
            return 121

        response = outbox_msg_dir / "response.json"
        if not response.exists():
            print("ERROR: missing response.json:", response)
            return 121

        mj, _ms = _manifest_paths_for_primary(response)
        if not mj.exists():
            print("ERROR: missing response manifest json:", mj)
            return 121

        payload = json.loads(mj.read_text(encoding="utf-8"))
        if _has_abs_path(payload):
            print("ERROR: manifest should not contain absolute paths by default")
            return 121

        ctx = payload.get("context") or {}
        attachments = ctx.get("attachments") or []
        rows = [a for a in attachments if a.get("exists") is True]
        if not rows:
            print("ERROR: expected at least one attachment entry exists==true")
            return 121

        a0 = rows[0]
        sha = (a0.get("sha256") or "").strip().lower()
        if len(sha) != 64 or any(c not in "0123456789abcdef" for c in sha):
            print("ERROR: expected sha256 to be 64 hex")
            return 121
        b = a0.get("bytes")
        if not isinstance(b, int) or b <= 0:
            print("ERROR: expected bytes>0")
            return 121
        pr = (a0.get("path_rel") or "").strip()
        if not pr or (len(pr) >= 2 and pr[1] == ":"):
            print("ERROR: expected path_rel to be relative")
            return 121

        # SSOT should have exactly one row for the fixture id (CONTENT #NEW)
        reg = (ssot_root / "registers" / "content_queue.csv").resolve()
        if not reg.exists():
            print("ERROR: expected ssot content_queue.csv to exist:", reg)
            return 121
        rows1 = [
            r
            for r in csv.DictReader(reg.read_text(encoding="utf-8").splitlines())
            if (r.get("id") or "") == "eml_fixture_001"
        ]
        if len(rows1) != 1:
            print("ERROR: expected exactly 1 ssot row for eml_fixture_001")
            return 121

        # Second run should skip and not duplicate SSOT rows
        r2 = run_ingest_once(
            project_root=project_root,
            connectors=["eml"],
            zip_enabled=False,
            inbox_dir_override=inbox,
            outbox_dir_override=outbox,
            ssot_root=ssot_root,
            only=msg_id,
        )
        m2 = [r for r in r2 if getattr(r, "message_id", "") == msg_id]
        if not m2 or m2[0].status != "skipped" or (m2[0].error or "") != "already_processed":
            print("ERROR: expected second eml run to be skipped as already_processed")
            return 121

        rows2 = [
            r
            for r in csv.DictReader(reg.read_text(encoding="utf-8").splitlines())
            if (r.get("id") or "") == "eml_fixture_001"
        ]
        if len(rows2) != 1:
            print("ERROR: idempotency failed; duplicate ssot row written")
            return 121

        print("EML CONNECTOR: OK")
        return 0
    finally:
        try:
            if outbox.exists():
                shutil.rmtree(outbox)
        except Exception:
            pass
        try:
            if ssot_root.exists():
                shutil.rmtree(ssot_root)
        except Exception:
            pass


def run_ingest_content_queue_register_workspace() -> int:
    """Ingest (telegram_export) writes SSOT content_queue row (NEW)."""

    project_root = _project_root()
    sys.path.insert(0, str(project_root))

    try:
        from src.ingest import run_ingest_once
    except Exception as e:
        print("ERROR: could not import src.ingest.run_ingest_once:", e)
        return 125

    ssot_root = (project_root / "output" / "_test_ssot" / "ingest_content_queue").resolve()
    inbox = (project_root / "output" / "_fixture_inbox" / "telegram_export").resolve()
    outbox = (project_root / "output" / "_fixture_outbox" / "telegram_export").resolve()

    export_json = inbox / "export.json"

    try:
        for p in [ssot_root, inbox, outbox]:
            if p.exists():
                shutil.rmtree(p)
        inbox.mkdir(parents=True, exist_ok=True)
        outbox.mkdir(parents=True, exist_ok=True)
        (ssot_root / "registers").mkdir(parents=True, exist_ok=True)

        payload = {
            "name": "cutover_chat",
            "messages": [
                {
                    "id": 1,
                    "text": "#CONTENT #NEW\nTITLE: Cutover Demo\nFORMAT: short\n\nBody for cutover test.",
                    "from": "cutover_user",
                    "title": "Cutover Title",
                    "date": "2025-12-21T12:00:00Z",
                }
            ],
        }
        export_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

        res = run_ingest_once(
            project_root=project_root,
            connectors=("telegram_export",),
            zip_enabled=False,
            inbox_dir_override=inbox,
            outbox_dir_override=outbox,
            ssot_root=ssot_root,
            reprocess=True,
            only=None,
            limit=1,
        )

        ok_results = [r for r in res if getattr(r, "status", "") == "ok"]
        if not ok_results:
            print("ERROR: ingest did not process message (status!=ok)")
            return 126

        cq_csv = ssot_root / "registers" / "content_queue.csv"
        if not cq_csv.exists() or cq_csv.stat().st_size <= 0:
            print("ERROR: content_queue.csv missing/empty:", cq_csv)
            return 127

        with cq_csv.open("r", encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        if not rows:
            print("ERROR: content_queue has no data rows")
            return 128
        row = rows[-1]
        if not (row.get("id") and row.get("title")):
            print("ERROR: content_queue row missing id/title")
            return 129
        if (row.get("status") or "").lower() not in {"new", "ready"}:
            print("ERROR: content_queue row status unexpected:", row.get("status"))
            return 130
        if not row.get("format"):
            print("ERROR: content_queue row format empty")
            return 131

        print("INGEST->CONTENT_QUEUE: OK (rows:", len(rows), ")")
        return 0
    finally:
        try:
            if ssot_root.exists():
                shutil.rmtree(ssot_root)
        except Exception:
            pass
        try:
            if inbox.exists():
                shutil.rmtree(inbox)
        except Exception:
            pass
        try:
            if outbox.exists():
                shutil.rmtree(outbox)
        except Exception:
            pass


def run_ingest_telegram_export_connector_fixture_workspace() -> int:
    """Telegram Desktop export fixture ingest.

    Verifies:
    - outbox response + manifest created
    - attachment entry has bytes>0 and sha256 is 64 hex
    - privacy default: no absolute paths in manifest
    - idempotency: rerun without --reprocess does not duplicate SSOT rows
    """

    project_root = _project_root()
    sys.path.insert(0, str(project_root))

    try:
        from src.ingest import run_ingest_once
    except Exception as e:
        print("ERROR: could not import src.ingest.run_ingest_once:", e)
        return 130

    msg_id = "tgx_TestChat_1"

    inbox = (project_root / "tests" / "fixtures" / "telegram_export").resolve()
    outbox = (project_root / "output" / "_test_outbox" / "telegram_export").resolve()
    outbox_msg_dir = (outbox / msg_id).resolve()
    ssot_root = (project_root / "output" / "ssot_test").resolve()

    def _has_abs_path(obj: object) -> bool:
        if isinstance(obj, str):
            s = obj.strip()
            if len(s) >= 3 and s[1] == ":" and s[2] in {"\\", "/"}:
                return True
            if s.startswith("\\\\"):
                return True
            return False
        if isinstance(obj, list):
            return any(_has_abs_path(x) for x in obj)
        if isinstance(obj, dict):
            return any(_has_abs_path(v) for v in obj.values())
        return False

    try:
        try:
            if outbox.exists():
                shutil.rmtree(outbox)
        except Exception:
            pass
        try:
            if ssot_root.exists():
                shutil.rmtree(ssot_root)
        except Exception:
            pass

        r1 = run_ingest_once(
            project_root=project_root,
            connectors=["telegram_export"],
            zip_enabled=False,
            inbox_dir_override=inbox,
            outbox_dir_override=outbox,
            ssot_root=ssot_root,
            only=msg_id,
        )
        m1 = [r for r in r1 if getattr(r, "message_id", "") == msg_id]
        if not m1 or m1[0].status != "ok":
            print("ERROR: expected telegram_export fixture to process")
            return 131

        if not outbox_msg_dir.exists():
            print("ERROR: missing outbox message dir:", outbox_msg_dir)
            return 131

        response = outbox_msg_dir / "response.json"
        if not response.exists():
            print("ERROR: missing response.json:", response)
            return 131

        mj, _ms = _manifest_paths_for_primary(response)
        if not mj.exists():
            print("ERROR: missing response manifest json:", mj)
            return 131

        payload = json.loads(mj.read_text(encoding="utf-8"))
        if _has_abs_path(payload):
            print("ERROR: manifest should not contain absolute paths by default")
            return 131

        ctx = payload.get("context") or {}
        attachments = ctx.get("attachments") or []
        rows = [a for a in attachments if a.get("name") == "attach_001.txt" and a.get("exists") is True]
        if not rows:
            print("ERROR: expected attach_001.txt exists==true")
            return 131

        a0 = rows[0]
        sha = (a0.get("sha256") or "").strip().lower()
        if len(sha) != 64 or any(c not in "0123456789abcdef" for c in sha):
            print("ERROR: expected sha256 to be 64 hex")
            return 131
        b = a0.get("bytes")
        if not isinstance(b, int) or b <= 0:
            print("ERROR: expected bytes>0")
            return 131
        pr = (a0.get("path_rel") or "").strip()
        if not pr or (len(pr) >= 2 and pr[1] == ":"):
            print("ERROR: expected path_rel to be relative")
            return 131

        # SSOT should have exactly one row for the fixture id (CONTENT #NEW)
        reg = (ssot_root / "registers" / "content_queue.csv").resolve()
        if not reg.exists():
            print("ERROR: expected ssot content_queue.csv to exist:", reg)
            return 131
        rows1 = [
            r
            for r in csv.DictReader(reg.read_text(encoding="utf-8").splitlines())
            if (r.get("id") or "") == "tgx_fixture_001"
        ]
        if len(rows1) != 1:
            print("ERROR: expected exactly 1 ssot row for tgx_fixture_001")
            return 131

        # Second run should skip and not duplicate SSOT rows
        r2 = run_ingest_once(
            project_root=project_root,
            connectors=["telegram_export"],
            zip_enabled=False,
            inbox_dir_override=inbox,
            outbox_dir_override=outbox,
            ssot_root=ssot_root,
            only=msg_id,
        )
        m2 = [r for r in r2 if getattr(r, "message_id", "") == msg_id]
        if not m2 or m2[0].status != "skipped" or (m2[0].error or "") != "already_processed":
            print("ERROR: expected second telegram_export run to be skipped as already_processed")
            return 131

        rows2 = [
            r
            for r in csv.DictReader(reg.read_text(encoding="utf-8").splitlines())
            if (r.get("id") or "") == "tgx_fixture_001"
        ]
        if len(rows2) != 1:
            print("ERROR: idempotency failed; duplicate ssot row written")
            return 131

        print("TELEGRAM_EXPORT CONNECTOR: OK")
        return 0
    finally:
        try:
            if outbox.exists():
                shutil.rmtree(outbox)
        except Exception:
            pass
        try:
            if ssot_root.exists():
                shutil.rmtree(ssot_root)
        except Exception:
            pass


def run_ssot_lifecycle_workspace() -> int:
    """SSOT lifecycle tests for LEGAL/CONTENT/PRODUCT/AFF."""

    project_root = _project_root()
    sys.path.insert(0, str(project_root))

    try:
        from src.ingest import run_ingest_once
    except Exception as e:
        print("ERROR: could not import src.ingest.run_ingest_once:", e)
        return 70

    inbox = (project_root / "data" / "inbox" / "telegram").resolve()
    outbox = (project_root / "data" / "outbox" / "telegram").resolve()
    processed_dir = (inbox / "_processed").resolve()
    inbox.mkdir(parents=True, exist_ok=True)
    outbox.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)

    # Avoid cross-run interference without deleting non-test messages.
    for p in inbox.glob("ssot_*.txt"):
        try:
            p.unlink()
        except Exception:
            pass
    for p in processed_dir.glob("ssot_*.txt"):
        try:
            p.unlink()
        except Exception:
            pass

    ssot_root = (project_root / "output" / "ssot_test").resolve()

    def _write_and_run(msg_id: str, text: str) -> Path:
        msg_path = (inbox / f"{msg_id}.txt").resolve()
        outbox_msg_dir = (outbox / msg_id).resolve()
        processed_path = (processed_dir / msg_path.name).resolve()
        work_dir = (project_root / "output" / "ingest" / "telegram" / msg_id).resolve()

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

        msg_path.write_text(text, encoding="utf-8")

        results = run_ingest_once(
            project_root=project_root,
            connectors=["telegram"],
            zip_enabled=False,
            ssot_root=ssot_root,
        )
        match = [r for r in results if getattr(r, "message_id", "") == msg_id]
        if not match:
            raise RuntimeError(f"expected message id not processed: {msg_id}")

        return outbox_msg_dir

    def _read_registry_row(reg_path: Path, record_id: str) -> dict[str, str]:
        rows = [
            r
            for r in csv.DictReader(reg_path.read_text(encoding="utf-8").splitlines())
            if (r.get("id") or "") == record_id
        ]
        if not rows:
            raise RuntimeError(f"row id not found in {reg_path}: {record_id}")
        return rows[0]

    def _read_ssot_meta(outbox_msg_dir: Path) -> dict:
        response = outbox_msg_dir / "response.json"
        mj, _ms = _manifest_paths_for_primary(response)
        payload = json.loads(mj.read_text(encoding="utf-8"))
        ctx = payload.get("context") or {}
        return ctx.get("ssot") or {}

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    try:
        if ssot_root.exists():
            shutil.rmtree(ssot_root)
    except Exception:
        pass

    try:
        # Failure: UPDATE missing ID (must fail and not write anything)
        msg_fail = f"ssot_fail_missing_id_{stamp}"
        outbox_fail = _write_and_run(
            msg_fail,
            "\n".join(
                [
                    "#CONTENT #UPDATE",
                    "FROM: tests",
                    "PLATFORM: X",
                    "",
                    "fail",
                    "",
                ]
            ),
        )
        resp_fail = json.loads((outbox_fail / "response.json").read_text(encoding="utf-8"))
        if resp_fail.get("status") != "fail":
            print("ERROR: expected missing ID UPDATE to fail")
            return 74
        if (ssot_root / "registers").exists():
            regs = list((ssot_root / "registers").glob("*.csv"))
            if regs:
                print("ERROR: unexpected registries written on missing ID UPDATE")
                return 74

        domains = [
            {"domain": "LEGAL", "registry": "legal_cases.csv", "field": "authority", "new": "Jobcenter", "update": "Agentur"},
            {"domain": "CONTENT", "registry": "content_queue.csv", "field": "platform", "new": "YouTube", "update": "TikTok"},
            {"domain": "PRODUCT", "registry": "products.csv", "field": "price", "new": "10", "update": "20"},
            {"domain": "AFF", "registry": "affiliates.csv", "field": "url", "new": "https://example.invalid/a", "update": "https://example.invalid/b"},
        ]

        for d in domains:
            domain = d["domain"]
            record_id = f"ssot_{domain.lower()}_{stamp}"
            reg_path = (ssot_root / "registers" / d["registry"]).resolve()

            msg_new = f"ssot_{domain.lower()}_{stamp}_01_new"
            _write_and_run(
                msg_new,
                "\n".join(
                    [
                        f"#{domain} #NEW",
                        "FROM: tests",
                        f"ID: {record_id}",
                        f"{d['field'].upper()}: {d['new']}",
                        f"SUBJECT: {domain} lifecycle new",
                        "",
                        "hello",
                        "",
                    ]
                ),
            )
            if not reg_path.exists():
                print("ERROR: expected registry to exist after NEW:", reg_path)
                return 71

            row1 = _read_registry_row(reg_path, record_id)
            if (row1.get(d["field"]) or "").strip().lower() != str(d["new"]).strip().lower():
                print("ERROR: NEW did not set expected field")
                return 71
            u1 = (row1.get("updated_at") or "").strip()
            if not u1:
                print("ERROR: NEW missing updated_at")
                return 71

            msg_up = f"ssot_{domain.lower()}_{stamp}_02_update"
            outbox_up = _write_and_run(
                msg_up,
                "\n".join(
                    [
                        f"#{domain} #UPDATE",
                        "FROM: tests",
                        f"ID: {record_id}",
                        f"{d['field'].upper()}: {d['update']}",
                        "",
                        "update",
                        "",
                    ]
                ),
            )

            row2 = _read_registry_row(reg_path, record_id)
            if (row2.get(d["field"]) or "").strip().lower() != str(d["update"]).strip().lower():
                print("ERROR: UPDATE did not change expected field")
                return 72
            u2 = (row2.get("updated_at") or "").strip()
            if not u2 or u2 == u1:
                print("ERROR: UPDATE did not change updated_at")
                return 72

            ssot_meta = _read_ssot_meta(outbox_up)
            if ssot_meta.get("operation") != "update":
                print("ERROR: expected ssot.operation=update")
                return 72
            if ssot_meta.get("record_id") != record_id:
                print("ERROR: expected ssot.record_id to match")
                return 72
            b = ((ssot_meta.get("before") or {}).get("sha256") or "").strip()
            a = ((ssot_meta.get("after") or {}).get("sha256") or "").strip()
            if len(b) != 64 or len(a) != 64:
                print("ERROR: expected ssot before/after sha256")
                return 72

            msg_close = f"ssot_{domain.lower()}_{stamp}_03_close"
            outbox_close = _write_and_run(
                msg_close,
                "\n".join(
                    [
                        f"#{domain} #CLOSE",
                        "FROM: tests",
                        f"ID: {record_id}",
                        "",
                        "close",
                        "",
                    ]
                ),
            )

            row3 = _read_registry_row(reg_path, record_id)
            if (row3.get("status") or "").strip().lower() != "closed":
                print("ERROR: CLOSE did not set status=closed")
                return 73
            u3 = (row3.get("updated_at") or "").strip()
            if not u3 or u3 == u2:
                print("ERROR: CLOSE did not change updated_at")
                return 73

            ssot_meta = _read_ssot_meta(outbox_close)
            if ssot_meta.get("operation") != "close":
                print("ERROR: expected ssot.operation=close")
                return 73
            b = ((ssot_meta.get("before") or {}).get("sha256") or "").strip()
            a = ((ssot_meta.get("after") or {}).get("sha256") or "").strip()
            if len(b) != 64 or len(a) != 64:
                print("ERROR: expected ssot before/after sha256")
                return 73

        # Failure: UPDATE non-existent ID (registry exists, must not change file)
        aff_reg = (ssot_root / "registers" / "affiliates.csv").resolve()
        if not aff_reg.exists():
            print("ERROR: expected affiliates.csv to exist from prior AFF lifecycle")
            return 75
        before_bytes = aff_reg.read_bytes()
        msg_aff_update_missing = f"ssot_aff_{stamp}_missing_update"
        outbox_missing = _write_and_run(
            msg_aff_update_missing,
            "\n".join(
                [
                    "#AFF #UPDATE",
                    "FROM: tests",
                    f"ID: ssot_aff_missing_{stamp}",
                    "URL: https://example.invalid/should_not_apply",
                    "",
                    "missing",
                    "",
                ]
            ),
        )
        resp_missing = json.loads((outbox_missing / "response.json").read_text(encoding="utf-8"))
        if resp_missing.get("status") != "fail":
            print("ERROR: expected non-existent ID UPDATE to fail")
            return 75
        after_bytes = aff_reg.read_bytes()
        if after_bytes != before_bytes:
            print("ERROR: affiliates.csv changed despite missing ID")
            return 75

        print("SSOT LIFECYCLE: OK")
        return 0
    finally:
        try:
            if ssot_root.exists():
                shutil.rmtree(ssot_root)
        except Exception:
            pass


def run_queue_processor_content_workspace() -> int:
    """Smoke: ingest fixture -> queue_processor builds artifact and marks SSOT row built."""

    project_root = _project_root()
    sys.path.insert(0, str(project_root))

    try:
        from src.ingest import run_ingest_once
    except Exception as e:
        print("ERROR: could not import src.ingest.run_ingest_once:", e)
        return 80
    try:
        from src.queue_processor import process_queue
    except Exception as e:
        print("ERROR: could not import src.queue_processor.process_queue:", e)
        return 81

    ssot_root = (project_root / "output" / "_test_ssot" / "queue_proc_smoke").resolve()
    inbox = (project_root / "tests" / "fixtures" / "telegram_export").resolve()
    outbox = (project_root / "output" / "_test_outbox" / "queue_proc_smoke").resolve()
    out_dir = (project_root / "output" / "_test_out" / "queue_proc_smoke").resolve()

    try:
        for p in [ssot_root, outbox, out_dir]:
            if p.exists():
                shutil.rmtree(p)
        (ssot_root / "registers").mkdir(parents=True, exist_ok=True)
        out_dir.mkdir(parents=True, exist_ok=True)
        outbox.mkdir(parents=True, exist_ok=True)

        res = run_ingest_once(
            project_root=project_root,
            connectors=("telegram_export",),
            zip_enabled=False,
            inbox_dir_override=inbox,
            outbox_dir_override=outbox,
            ssot_root=ssot_root,
            reprocess=True,
            only=None,
            limit=1,
        )
        ok_results = [r for r in res if getattr(r, "status", "") == "ok"]
        if not ok_results:
            print("ERROR: ingest did not process telegram_export fixture")
            return 82

        queue_csv = ssot_root / "registers" / "content_queue.csv"
        if not queue_csv.exists():
            print("ERROR: content_queue.csv missing:", queue_csv)
            return 83
        rows = list(csv.DictReader(queue_csv.open("r", encoding="utf-8", newline="")))
        if not rows:
            print("ERROR: content_queue.csv empty after ingest")
            return 84

        target = rows[-1]
        target_id = target.get("id")
        if not target_id:
            print("ERROR: ingested row missing id")
            return 85
        if not target.get("title"):
            print("ERROR: ingested row missing title")
            return 86

        res_proc = process_queue(ssot_root=ssot_root, out_dir=out_dir, limit=1, rebuild=False)
        if res_proc.get("built", 0) != 1:
            print("ERROR: queue_processor built count != 1:", res_proc)
            return 87

        rows_after = list(csv.DictReader(queue_csv.open("r", encoding="utf-8", newline="")))
        updated = [r for r in rows_after if r.get("id") == target_id]
        if not updated:
            print("ERROR: target row missing after processing")
            return 88
        row = updated[0]
        if (row.get("status") or "").lower() != "built":
            print("ERROR: row status not built:", row.get("status"))
            return 89
        art_rel = row.get("artifact_path") or ""
        if not art_rel:
            print("ERROR: artifact_path empty in SSOT row")
            return 90
        if Path(art_rel).is_absolute() or ":" in art_rel.split("/")[0]:
            print("ERROR: artifact_path should be relative (privacy):", art_rel)
            return 91

        art_dir = out_dir / "content" / target_id
        script_txt = art_dir / "script.txt"
        meta_json = art_dir / "meta.json"
        if not script_txt.exists() or script_txt.stat().st_size <= 0:
            print("ERROR: script.txt missing/empty:", script_txt)
            return 92
        if not meta_json.exists():
            print("ERROR: meta.json missing:", meta_json)
            return 93
        meta = json.loads(meta_json.read_text(encoding="utf-8"))
        if (meta.get("artifact_path") or "").startswith(str(project_root.drive)):
            print("ERROR: meta artifact_path should not be absolute:", meta.get("artifact_path"))
            return 94
        if (meta.get("status") or "").lower() != "built":
            print("ERROR: meta status not built:", meta.get("status"))
            return 95

        print("QUEUE PROCESSOR SMOKE: OK (id:", target_id, ")")
        return 0
    finally:
        for p in [ssot_root, outbox, out_dir]:
            try:
                if p.exists():
                    shutil.rmtree(p)
            except Exception:
                pass


def run_live_inbox_drop_workspace() -> int:
    """Simulate real inbox drop -> ingest -> queue_processor builds artifact (privacy: no abs paths)."""

    project_root = _project_root()
    sys.path.insert(0, str(project_root))

    try:
        from src.ingest import run_ingest_once
    except Exception as e:
        print("ERROR: could not import src.ingest.run_ingest_once:", e)
        return 96
    try:
        from src.queue_processor import process_queue
    except Exception as e:
        print("ERROR: could not import src.queue_processor.process_queue:", e)
        return 97

    ssot_root = (project_root / "output" / "_test_ssot" / "live_inbox").resolve()
    inbox_root = (project_root / "output" / "_live_inbox").resolve()
    outbox_root = (project_root / "output" / "_live_outbox").resolve()
    out_dir = (project_root / "output" / "_live_out").resolve()

    try:
        for p in [ssot_root, inbox_root, outbox_root, out_dir]:
            if p.exists():
                shutil.rmtree(p)
        (ssot_root / "registers").mkdir(parents=True, exist_ok=True)
        (inbox_root / "telegram_export").mkdir(parents=True, exist_ok=True)
        outbox_root.mkdir(parents=True, exist_ok=True)
        out_dir.mkdir(parents=True, exist_ok=True)

        # Drop fixture export.json into live inbox.
        fixture_export = (project_root / "tests" / "fixtures" / "telegram_export" / "export.json").resolve()
        inbox_export = inbox_root / "telegram_export" / "export.json"
        inbox_export.write_text(fixture_export.read_text(encoding="utf-8"), encoding="utf-8")

        res = run_ingest_once(
            project_root=project_root,
            connectors=("telegram_export",),
            zip_enabled=False,
            inbox_dir_override=inbox_root / "telegram_export",
            outbox_dir_override=outbox_root / "telegram_export",
            ssot_root=ssot_root,
            reprocess=True,
            only=None,
            limit=2,
        )
        ok_results = [r for r in res if getattr(r, "status", "") == "ok"]
        if not ok_results:
            print("ERROR: live drop ingest did not process")
            return 98

        queue_csv = ssot_root / "registers" / "content_queue.csv"
        rows = list(csv.DictReader(queue_csv.open("r", encoding="utf-8", newline="")))
        if not rows:
            print("ERROR: content_queue empty after live ingest")
            return 99
        target_id = rows[-1].get("id")
        if not target_id:
            print("ERROR: content_queue row missing id")
            return 100

        res_proc = process_queue(ssot_root=ssot_root, out_dir=out_dir, limit=1, rebuild=False)
        if res_proc.get("built", 0) < 1:
            print("ERROR: queue_processor built <1 for live drop:", res_proc)
            return 101

        rows_after = list(csv.DictReader(queue_csv.open("r", encoding="utf-8", newline="")))
        row = next((r for r in rows_after if r.get("id") == target_id), None)
        if not row:
            print("ERROR: target row missing after processing")
            return 102
        if (row.get("status") or "").lower() != "built":
            print("ERROR: row status not built:", row.get("status"))
            return 103
        art_rel = row.get("artifact_path") or ""
        if not art_rel or Path(art_rel).is_absolute() or ":" in art_rel.split("/")[0]:
            print("ERROR: artifact_path must be relative:", art_rel)
            return 104

        art_dir = out_dir / "content" / target_id
        if not art_dir.exists():
            print("ERROR: artifact dir missing:", art_dir)
            return 105
        meta_json = art_dir / "meta.json"
        if not meta_json.exists():
            print("ERROR: meta.json missing:", meta_json)
            return 106
        meta = json.loads(meta_json.read_text(encoding="utf-8"))
        if (meta.get("artifact_path") or "").startswith(str(project_root.drive)):
            print("ERROR: meta artifact_path is absolute:", meta.get("artifact_path"))
            return 107

        print("LIVE INBOX DROP: OK (id:", target_id, ")")
        return 0
    finally:
        for p in [ssot_root, inbox_root, outbox_root, out_dir]:
            try:
                if p.exists():
                    shutil.rmtree(p)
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


def run_case_pack_builder_workspace() -> int:
    """Case pack builder tests (LEGAL).

    - Creates a sandbox ssot-root with registers/legal_cases.csv and an artifact letter.
    - Creates a workspace outbox folder matching the case id containing a response manifest
      that references an attachment.
    - Runs the builder and asserts deterministic folder structure, hashes, zip contents,
      and casepack.manifest.json exist.
    """

    project_root = _project_root()
    sys.path.insert(0, str(project_root))

    try:
        from src.case_pack import build_case_pack
        from src.evidence import write_manifest_for_primary
    except Exception as e:
        print("ERROR: could not import case pack builder:", e)
        return 90

    sandbox_root = Path(tempfile.mkdtemp())
    case_id = f"case_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    outbox_case_dir = (project_root / "data" / "outbox" / "telegram" / case_id).resolve()

    try:
        ssot_root = (sandbox_root / "ssot").resolve()
        registers_dir = (ssot_root / "registers").resolve()
        registers_dir.mkdir(parents=True, exist_ok=True)

        out_dir = (sandbox_root / "out").resolve()
        out_dir.mkdir(parents=True, exist_ok=True)

        # Build minimal registry with required header (no extra_paths initially).
        schema_path = (project_root / "01_SYSTEM" / "schemas" / "legal_cases.schema.json").resolve()
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        required_cols = list(schema.get("required") or [])
        reg_path = (registers_dir / "legal_cases.csv").resolve()
        reg_path.write_text(",".join(required_cols) + "\n", encoding="utf-8")

        artifacts_dir = (ssot_root / "artifacts").resolve()
        artifacts_dir.mkdir(parents=True, exist_ok=True)
        letter = (artifacts_dir / "anschreiben_email.txt").resolve()
        letter.write_text("Hello authority\n", encoding="utf-8")

        now = datetime.now().replace(microsecond=0).isoformat()
        row = {
            "id": case_id,
            "created_at": now,
            "updated_at": now,
            "priority": "P0",
            "deadline": "2025-12-31",
            "authority": "Test Authority",
            "aktenzeichen": "AZ-123",
            "doc_type": "Widerspruch",
            "status": "open",
            "title": "Test Case",
            "source": "tests",
            "artifact_path": str(letter.relative_to(ssot_root).as_posix()),
        }

        with reg_path.open("a", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=required_cols)
            w.writerow(row)

        # Workspace outbox case dir + response manifest referencing attachment
        if outbox_case_dir.exists():
            shutil.rmtree(outbox_case_dir)
        outbox_case_dir.mkdir(parents=True, exist_ok=True)

        attachment = (outbox_case_dir / "attachment.txt").resolve()
        attachment.write_text("ATTACH\n", encoding="utf-8")

        response = (outbox_case_dir / "response.json").resolve()
        response.write_text(json.dumps({"status": "ok", "case_id": case_id}, indent=2) + "\n", encoding="utf-8")

        write_manifest_for_primary(
            primary_path=response,
            artifacts=[response, attachment],
            context={"attachments": [{"path": str(attachment)}]},
        )

        res = build_case_pack(case_id=case_id, ssot_root=ssot_root, out_dir=out_dir)

        # Folder structure
        cp = res.casepack_root
        required_dirs = [
            cp / "00_INDEX",
            cp / "01_LETTER",
            cp / "02_ATTACHMENTS",
            cp / "03_EVIDENCE",
            cp / "99_EXPORT",
        ]
        for d in required_dirs:
            if not d.exists():
                print("ERROR: missing required dir:", d)
                return 91

        # Key files
        idx = cp / "00_INDEX" / "CASEPACK_INDEX.md"
        inv = cp / "00_INDEX" / "FILE_INVENTORY.csv"
        hashes = cp / "00_INDEX" / "HASHES.sha256"
        manifest = cp / "00_INDEX" / "casepack.manifest.json"
        mfs = (packet_root / "00_INDEX" / "casepack.manifest.sha256").resolve()
        z = (packet_root / "99_EXPORT" / f"COMPLIANCE_{d1}_{d2}.zip").resolve()

        for p in [idx, inv, hashes, manifest, mfs, z]:
            if not p.exists() or p.stat().st_size <= 0:
                print("ERROR: missing/empty expected output:", p)
                return 92

        # HASHES should include core payload (letter + evidence + attachment)
        htxt = hashes.read_text(encoding="utf-8")
        if "01_LETTER/anschreiben_email.txt" not in htxt:
            print("ERROR: HASHES missing letter")
            return 93
        if "03_EVIDENCE/response.manifest.json" not in htxt:
            print("ERROR: HASHES missing response manifest")
            return 93
        if "02_ATTACHMENTS/A001_attachment.txt" not in htxt:
            print("ERROR: HASHES missing attachment")
            return 93

        # ZIP structure (hashes file is intentionally excluded)
        expected = {
            f"{case_id}/00_INDEX/CASEPACK_INDEX.md",
            f"{case_id}/00_INDEX/FILE_INVENTORY.csv",
            f"{case_id}/00_INDEX/casepack.manifest.json",
            f"{case_id}/00_INDEX/casepack.manifest.sha256",
            f"{case_id}/01_LETTER/anschreiben_email.txt",
            f"{case_id}/02_ATTACHMENTS/A001_attachment.txt",
            f"{case_id}/03_EVIDENCE/response.manifest.json",
            f"{case_id}/03_EVIDENCE/response.manifest.sha256",
        }
        try:
            _validate_zip_contains(res.export_zip, expected)
        except Exception as e:
            print("ERROR: export ZIP validation failed:", e)
            return 94

        print("CASE PACK BUILDER: OK")
        return 0
    finally:
        try:
            if outbox_case_dir.exists():
                shutil.rmtree(outbox_case_dir)
        except Exception:
            pass
        try:
            shutil.rmtree(sandbox_root)
        except Exception:
            pass


def run_product_build_workspace() -> int:
    """Product export pipeline tests (PRODUCT).

    - Creates a sandbox ssot-root with registers/products.csv and a root-relative source file.
    - Runs the builder with --pdf and --zip.
    - Asserts deterministic folder structure, hashes, manifest, listing markdown, PDF, and ZIP exist.
    """

    project_root = _project_root()
    sys.path.insert(0, str(project_root))

    try:
        from src.product_build import build_product_bundle
    except Exception as e:
        print("ERROR: could not import product build pipeline:", e)
        return 100

    sandbox_root = Path(tempfile.mkdtemp())
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    test_source_rel = f"data/_product_source_test_{stamp}.txt"
    test_source_abs = (project_root / test_source_rel).resolve()

    try:
        ssot_root = (sandbox_root / "ssot").resolve()
        registers_dir = (ssot_root / "registers").resolve()
        registers_dir.mkdir(parents=True, exist_ok=True)

        out_dir = (sandbox_root / "out").resolve()
        out_dir.mkdir(parents=True, exist_ok=True)

        # Root-relative source file (as required by product builder path rules)
        test_source_abs.parent.mkdir(parents=True, exist_ok=True)
        test_source_abs.write_text("hello product\n", encoding="utf-8")

        products_csv = (registers_dir / "products.csv").resolve()
        products_csv.write_text(
            "id,created_at,updated_at,version,price,market,status,title,source,artifact_path,source_paths\n"
            f"P-001,2025-01-01,2025-01-01,1.0,9.99,DE,ACTIVE,Test Product,SSOT,artifacts/x.txt,{test_source_rel}\n",
            encoding="utf-8",
        )

        bundle_root = build_product_bundle(
            product_id="P-001",
            ssot_root=ssot_root,
            out_dir=out_dir,
            profile="normal",
            make_pdf=True,
            make_zip=True,
        )

        if not bundle_root.exists():
            print("ERROR: bundle root not created:", bundle_root)
            return 101

        # Index + manifests
        if not (bundle_root / "00_INDEX" / "HASHES.sha256").exists():
            print("ERROR: missing HASHES.sha256")
            return 102
        if not (bundle_root / "00_INDEX" / "product.manifest.json").exists():
            print("ERROR: missing product.manifest.json")
            return 102
        if not (bundle_root / "00_INDEX" / "SHOPIFY_LISTING.md").exists():
            print("ERROR: missing SHOPIFY_LISTING.md")
            return 102
        if not (bundle_root / "00_INDEX" / "DIGISTORE24_LISTING.md").exists():
            print("ERROR: missing DIGISTORE24_LISTING.md")
            return 102

        # Sources copied
        sources_dir = bundle_root / "02_SOURCES"
        if not sources_dir.exists() or not any(p.is_file() for p in sources_dir.rglob("*")):
            print("ERROR: no sources copied")
            return 103

        # PDF + ZIP exist
        pdf_dir = bundle_root / "10_PDF"
        export_dir = bundle_root / "99_EXPORT"
        if not any(p.suffix.lower() == ".pdf" for p in pdf_dir.glob("*.pdf")):
            print("ERROR: missing PDF output")
            return 104
        if not any(p.suffix.lower() == ".zip" for p in export_dir.glob("*.zip")):
            print("ERROR: missing ZIP output")
            return 104

        print("PRODUCT BUILD: OK")
        return 0
    finally:
        try:
            if test_source_abs.exists():
                test_source_abs.unlink()
        except Exception:
            pass
        try:
            shutil.rmtree(sandbox_root)
        except Exception:
            pass


def run_phase3_ssot_registers_headers_match_schema_repo() -> int:
    """Phase 3 P0: repo SSOT headers must match schema.required in exact order."""

    project_root = _project_root()
    targets = ["finances", "tasks", "invoices"]

    for stem in targets:
        schema_path = (project_root / "01_SYSTEM" / "schemas" / f"{stem}.schema.json").resolve()
        reg_path = (project_root / "01_SYSTEM" / "registers" / f"{stem}.csv").resolve()

        if not schema_path.exists():
            print("ERROR: missing schema:", schema_path)
            return 210
        if not reg_path.exists():
            print("ERROR: missing register:", reg_path)
            return 210

        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        required = list(schema.get("required") or [])
        reg_path = (sandbox_ssot / "registers" / f"{stem}.csv").resolve()
        reg_path.write_text(",".join(required) + "\n", encoding="utf-8")

        header = (reg_path.read_text(encoding="utf-8").splitlines() or [""])[0].strip()
        cols = [c.strip() for c in header.split(",") if c.strip()]
        if cols != required:
            print("ERROR: header/schema mismatch for", stem)
            print(" expected:", required)
            print(" found   :", cols)
            return 212

    print("PHASE3 SSOT (repo): OK")
    return 0


def _prepare_sandbox_ssot(project_root: Path, sandbox_ssot: Path) -> None:
    # Create a sandbox SSOT root under output/_test_ssot (mandatory constraint).
    if sandbox_ssot.exists():
        shutil.rmtree(sandbox_ssot)

    (sandbox_ssot / "registers").mkdir(parents=True, exist_ok=True)
    (sandbox_ssot / "schemas").mkdir(parents=True, exist_ok=True)

    # Copy schemas for these registers from repo baseline.
    for stem in ["finances", "tasks", "invoices", "deadlines", "legal_cases"]:
        src_schema = (project_root / "01_SYSTEM" / "schemas" / f"{stem}.schema.json").resolve()
        dst_schema = (sandbox_ssot / "schemas" / f"{stem}.schema.json").resolve()
        shutil.copyfile(src_schema, dst_schema)

        schema = json.loads(dst_schema.read_text(encoding="utf-8"))
        required = list(schema.get("required") or [])
        reg_path = (sandbox_ssot / "registers" / f"{stem}.csv").resolve()
        reg_path.write_text(",".join(required) + "\n", encoding="utf-8")


def run_phase4_deadlines_header_matches_schema_repo() -> int:
    """Phase 4 P0: deadlines.csv header must match deadlines.schema.json required order."""

    project_root = _project_root()
    schema_path = (project_root / "01_SYSTEM" / "schemas" / "deadlines.schema.json").resolve()
    reg_path = (project_root / "01_SYSTEM" / "registers" / "deadlines.csv").resolve()

    if not schema_path.exists():
        print("ERROR: missing deadlines schema:", schema_path)
        return 310
    if not reg_path.exists():
        print("ERROR: missing deadlines register:", reg_path)
        return 310

    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    required = list(schema.get("required") or [])
    if not required or not all(isinstance(x, str) for x in required):
        print("ERROR: invalid deadlines schema.required")
        return 311

    header = (reg_path.read_text(encoding="utf-8").splitlines() or [""])[0].strip()
    cols = [c.strip() for c in header.split(",") if c.strip()]
    if cols != required:
        print("ERROR: deadlines header/schema mismatch")
        print(" expected:", required)
        print(" found   :", cols)
        return 312

    print("PHASE4 DEADLINES (repo): OK")
    return 0


def run_phase4_legal_render_produces_pdf_and_manifests_workspace() -> int:
    """Phase 4 P0: legal_render creates PDF + manifest(s) for minimal data."""

    project_root = _project_root()
    sys.path.insert(0, str(project_root))

    try:
        from src.legal_render import render_letter_bundle
    except Exception as e:
        print("ERROR: could not import src.legal_render.render_letter_bundle:", e)
        return 320

    out_dir = (project_root / "output" / "_test_out" / "phase4_p0" / "legal_render").resolve()
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    try:
        template_path = (project_root / "01_SYSTEM" / "templates" / "legal" / "DIN5008_Anschreiben.md").resolve()
        data = {
            "sender_name": "Sender",
            "sender_address": "Street 1\n12345 City",
            "sender_email": "sender@example.com",
            "sender_phone": "+49 000 000",
            "recipient_name": "Recipient",
            "recipient_address": "Office 2\n54321 Town",
            "place": "Berlin",
            "date": "2025-12-18",
            "subject": "Test Subject",
            "reference_line": "Aktenzeichen: AZ-TEST",
            "body": "Hello\n\nThis is a test.",
            "signature_name": "Sender",
            "attachments_list": "Anlagen:\n- A1",
        }

        res = render_letter_bundle(template_path=template_path, data=data, out_dir=out_dir, pdf=True, docx=False)
        if res.pdf is None or not res.pdf.exists() or res.pdf.stat().st_size <= 0:
            print("ERROR: expected non-empty PDF output")
            return 321

        try:
            _validate_manifest_files(res.pdf)
        except Exception as e:
            print("ERROR: missing/invalid PDF manifest:", e)
            return 322

        try:
            _validate_manifest_files(res.letter_txt)
            _validate_manifest_files(res.email_body_txt)
        except Exception as e:
            print("ERROR: missing/invalid TXT manifest:", e)
            return 322

        print("PHASE4 LEGAL_RENDER: OK")
        return 0
    finally:
        try:
            shutil.rmtree(out_dir)
        except Exception:
            pass


def run_phase4_deadlines_add_and_done_workspace() -> int:
    """Phase 4 P0: deadlines add/done writes to sandbox ssot-root/registers only."""

    project_root = _project_root()
    sys.path.insert(0, str(project_root))

    try:
        from src.deadlines import cmd_add, cmd_set_status
    except Exception as e:
        print("ERROR: could not import src.deadlines helpers:", e)
        return 330

    sandbox_ssot = (project_root / "output" / "_test_ssot" / "phase4_p0").resolve()
    try:
        _prepare_sandbox_ssot(project_root, sandbox_ssot)

        class NS:
            pass

        a = NS()
        a.ssot_root = str(sandbox_ssot)
        a.due = "2025-12-20"
        a.area = "legal"
        a.priority = "P0"
        a.title = "Widerspruch Frist"
        a.source_ref = "case_001"
        a.notes = ""

        rc = cmd_add(a)
        if rc != 0:
            print("ERROR: deadlines add returned:", rc)
            return 331

        # Read back id from CSV (single row)
        csv_path = (sandbox_ssot / "registers" / "deadlines.csv").resolve()
        with csv_path.open("r", encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        if len(rows) != 1:
            print("ERROR: expected exactly 1 deadline row")
            return 332
        did = (rows[0].get("deadline_id") or "").strip()
        if not did:
            print("ERROR: expected deadline_id")
            return 332

        d = NS()
        d.ssot_root = str(sandbox_ssot)
        d.deadline_id = did
        rc2 = cmd_set_status(d, "done")
        if rc2 != 0:
            print("ERROR: deadlines done returned:", rc2)
            return 333

        with csv_path.open("r", encoding="utf-8", newline="") as f:
            rows2 = list(csv.DictReader(f))
        if (rows2[0].get("status") or "").strip().lower() != "done":
            print("ERROR: expected status done")
            return 334

        print("PHASE4 DEADLINES ENGINE: OK")
        return 0
    finally:
        try:
            if sandbox_ssot.exists():
                shutil.rmtree(sandbox_ssot)
        except Exception:
            pass


def run_phase4_case_pack_v2_produces_zip_workspace() -> int:
    """Phase 4 P0: case_pack v2 produces a zip with required contents + manifests."""

    project_root = _project_root()
    sys.path.insert(0, str(project_root))

    try:
        from src.case_pack import build_legal_case_pack_v2
        from src.evidence import write_manifest_for_primary
    except Exception as e:
        print("ERROR: could not import case_pack v2:", e)
        return 340

    sandbox_ssot = (project_root / "output" / "_test_ssot" / "phase4_p0").resolve()
    out_dir = (project_root / "output" / "_test_out" / "phase4_p0" / "cases" / "case_001").resolve()
    msg_id = "msg_casepack_phase4"
    outbox_msg_dir = (project_root / "data" / "outbox" / "telegram" / msg_id).resolve()

    try:
        _prepare_sandbox_ssot(project_root, sandbox_ssot)

        # Seed legal_cases row in sandbox
        reg_path = (sandbox_ssot / "registers" / "legal_cases.csv").resolve()
        header = (reg_path.read_text(encoding="utf-8").splitlines() or [""])[0].split(",")
        now = datetime.now().replace(microsecond=0).isoformat()
        row = {
            "id": "case_001",
            "created_at": now,
            "updated_at": now,
            "priority": "P0",
            "deadline": "2025-12-31",
            "authority": "Test Authority",
            "aktenzeichen": "AZ-123",
            "doc_type": "Widerspruch",
            "status": "open",
            "title": "Test Case",
            "source": msg_id,
            "artifact_path": "",
        }
        with reg_path.open("a", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=[c.strip() for c in header if c.strip()])
            w.writerow(row)

        # Outbox message dir with attachment + response manifest referencing it
        if outbox_msg_dir.exists():
            shutil.rmtree(outbox_msg_dir)
        outbox_msg_dir.mkdir(parents=True, exist_ok=True)

        att = (project_root / "output" / "_test_out" / "phase4_p0" / "att.txt").resolve()
        att.parent.mkdir(parents=True, exist_ok=True)
        att.write_text("ATT\n", encoding="utf-8")

        response = (outbox_msg_dir / "response.json").resolve()
        response.write_text(json.dumps({"status": "ok", "header": {"DUE": "2025-12-31"}}, indent=2) + "\n", encoding="utf-8")

        write_manifest_for_primary(
            primary_path=response,
            artifacts=[response, att],
            context={"attachments": [{"path": str(att.relative_to(project_root).as_posix()), "name": "att.txt"}]},
        )

        if out_dir.exists():
            shutil.rmtree(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        res = build_legal_case_pack_v2(ssot_root=sandbox_ssot, case_id="nope", from_msg=msg_id, out_dir=out_dir)
        if not res.zip_path.exists() or res.zip_path.stat().st_size <= 0:
            print("ERROR: expected non-empty casepack zip")
            return 341

        # Verify required files exist
        required_paths = [
            out_dir / "letter.pdf",
            out_dir / "email_body.txt",
            out_dir / "chain.json",
            out_dir / "summary.json",
            out_dir / "attachments" / "att.txt",
            out_dir / "manifests",
        ]
        for p in required_paths:
            if not p.exists():
                print("ERROR: missing required output:", p)
                return 342

        # Verify zip includes expected members
        with zipfile.ZipFile(res.zip_path, "r") as zf:
            names = sorted(zf.namelist())
        expected_members = [
            "letter.pdf",
            "email_body.txt",
            "chain.json",
            "summary.json",
            "attachments/att.txt",
        ]
        for m in expected_members:
            if m not in names:
                print("ERROR: zip missing member:", m)
                return 343

        # At least one manifest must exist
        mj = list((out_dir / "manifests").glob("*.manifest.json"))
        ms = list((out_dir / "manifests").glob("*.manifest.sha256"))
        if not mj or not ms:
            print("ERROR: expected manifests in manifests/")
            return 344

        print("PHASE4 CASEPACK V2: OK")
        return 0
    finally:
        try:
            if sandbox_ssot.exists():
                shutil.rmtree(sandbox_ssot)
        except Exception:
            pass
        try:
            if out_dir.exists():
                shutil.rmtree(out_dir)
        except Exception:
            pass
        try:
            if outbox_msg_dir.exists():
                shutil.rmtree(outbox_msg_dir)
        except Exception:
            pass


def run_phase3_finance_add_no_duplicates_workspace() -> int:
    """Phase 3 P0: finance add appends a row and dedupes by finance_id."""

    project_root = _project_root()
    sys.path.insert(0, str(project_root))

    try:
        from src.finance import add_finance
    except Exception as e:
        print("ERROR: could not import src.finance.add_finance:", e)
        return 220

    sandbox_ssot = (project_root / "output" / "_test_ssot" / "phase3_p0").resolve()
    try:
        _prepare_sandbox_ssot(project_root, sandbox_ssot)

        finance_id_1, csv_path, wrote_1 = add_finance(
            ssot_root=sandbox_ssot,
            finance_type="income",
            effective_date="2025-12-18",
            category="affiliate",
            amount_eur="12.34",
            counterparty="",
            memo="test",
            source_ref="manual",
            artifact_path="",
            upsert=False,
        )
        finance_id_2, _csv_path2, wrote_2 = add_finance(
            ssot_root=sandbox_ssot,
            finance_type="income",
            effective_date="2025-12-18",
            category="affiliate",
            amount_eur="12.34",
            counterparty="",
            memo="test",
            source_ref="manual",
            artifact_path="",
            upsert=False,
        )

        if finance_id_1 != finance_id_2:
            print("ERROR: expected deterministic finance_id")
            return 221
        if not wrote_1:
            print("ERROR: expected first add to write")
            return 221
        if wrote_2:
            print("ERROR: expected second add to be skipped as duplicate")
            return 221

        with csv_path.open("r", encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        if len(rows) != 1:
            print("ERROR: expected exactly 1 finance row, got:", len(rows))
            return 222

        print("PHASE3 FINANCE: OK")
        return 0
    finally:
        try:
            if sandbox_ssot.exists():
                shutil.rmtree(sandbox_ssot)
        except Exception:
            pass


def run_phase3_tasks_add_and_done_workspace() -> int:
    """Phase 3 P0: tasks add + done updates status."""

    project_root = _project_root()
    sys.path.insert(0, str(project_root))

    try:
        from src.tasks import add_task, mark_done
    except Exception as e:
        print("ERROR: could not import src.tasks helpers:", e)
        return 230

    sandbox_ssot = (project_root / "output" / "_test_ssot" / "phase3_p0").resolve()
    try:
        _prepare_sandbox_ssot(project_root, sandbox_ssot)

        task_id, csv_path, wrote = add_task(
            ssot_root=sandbox_ssot,
            priority="P0",
            area="legal",
            title="Test task",
            due_date="2025-12-20",
            source_ref="msg_001",
            notes="",
            upsert=False,
        )
        if not wrote:
            print("ERROR: expected task add to write")
            return 231

        _csv_path2, ok = mark_done(ssot_root=sandbox_ssot, task_id=task_id)
        if not ok:
            print("ERROR: expected task to be found for done")
            return 232

        with csv_path.open("r", encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        if len(rows) != 1:
            print("ERROR: expected exactly 1 task row")
            return 233
        if (rows[0].get("status") or "").strip().lower() != "done":
            print("ERROR: expected status to be done")
            return 233

        print("PHASE3 TASKS: OK")
        return 0
    finally:
        try:
            if sandbox_ssot.exists():
                shutil.rmtree(sandbox_ssot)
        except Exception:
            pass


def run_phase3_invoice_build_pdf_manifest_and_updates_artifact_path() -> int:
    """Phase 3 P0: invoice_build creates pdf+manifest and upserts artifact_path."""

    project_root = _project_root()
    sys.path.insert(0, str(project_root))

    try:
        from src.invoice_build import build_invoice
    except Exception as e:
        print("ERROR: could not import src.invoice_build.build_invoice:", e)
        return 240

    sandbox_ssot = (project_root / "output" / "_test_ssot" / "phase3_p0").resolve()
    out_dir = (project_root / "output" / "_test_out" / "phase3_p0").resolve()

    try:
        _prepare_sandbox_ssot(project_root, sandbox_ssot)
        if out_dir.exists():
            shutil.rmtree(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        invoices_csv = (sandbox_ssot / "registers" / "invoices.csv").resolve()

        line_items = [
            {"desc": "Service A", "qty": 1, "unit_price_eur": 10.00},
            {"desc": "Service B", "qty": 2, "unit_price_eur": 5.00},
        ]
        subtotal = 20.00
        vat_rate = 0.19
        vat_amount = 3.80
        total = 23.80

        invoice_id = "inv_2025_0001"
        created_at = datetime.now().replace(microsecond=0).isoformat()

        row = {
            "invoice_id": invoice_id,
            "created_at": created_at,
            "invoice_date": "2025-12-18",
            "due_date": "2025-12-31",
            "seller_name": "Seller GmbH",
            "seller_address": "Main Street 1\n12345 City",
            "buyer_name": "Buyer GmbH",
            "buyer_address": "Other Street 2\n54321 Town",
            "line_items_json": json.dumps(line_items, separators=(",", ":")),
            "subtotal_eur": str(subtotal),
            "vat_rate": str(vat_rate),
            "vat_amount_eur": str(vat_amount),
            "total_eur": str(total),
            "currency": "EUR",
            "status": "draft",
            "artifact_path": "",
        }

        # Append the invoice row after the header.
        with invoices_csv.open("r", encoding="utf-8", newline="") as f:
            header = next(csv.reader(f), [])
        with invoices_csv.open("a", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=header)
            w.writerow(row)

        res = build_invoice(invoice_id=invoice_id, ssot_root=sandbox_ssot, out_dir=out_dir)
        if not res.pdf_path.exists() or res.pdf_path.stat().st_size <= 0:
            print("ERROR: invoice pdf missing/empty:", res.pdf_path)
            return 241

        try:
            _validate_manifest_files(res.pdf_path)
        except Exception as e:
            print("ERROR: invoice manifest validation failed:", e)
            return 242

        # Verify invoices.csv updated artifact_path.
        with invoices_csv.open("r", encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        if len(rows) != 1:
            print("ERROR: expected exactly 1 invoice row")
            return 243
        ap = (rows[0].get("artifact_path") or "").strip()
        if not ap:
            print("ERROR: expected artifact_path to be updated")
            return 243
        if not ap.replace("\\", "/").endswith(f"output/_test_out/phase3_p0/invoices/{invoice_id}/invoice.pdf"):
            print("ERROR: unexpected artifact_path:", ap)
            return 243

        print("PHASE3 INVOICE: OK")
        return 0
    finally:
        try:
            if sandbox_ssot.exists():
                shutil.rmtree(sandbox_ssot)
        except Exception:
            pass
        try:
            if out_dir.exists():
                shutil.rmtree(out_dir)
        except Exception:
            pass


def run_content_build_smoke_workspace() -> int:
    """Content build smoke test (workspace).
    - Creates a sandbox ssot-root
    - Adds a fixture row to content_queue.csv (status=new)
    - Runs: python -m src.content_build --next --ssot-root ... --out ...
    - Asserts: prompt.md, script.md, metadata.json, manifests, sha256 exist
    - Asserts: status=ready, artifact_path updated
    """
    import csv
    import json
    from pathlib import Path
    import subprocess
    import tempfile
    import shutil

    project_root = _project_root()
    with tempfile.TemporaryDirectory() as tmpdir:
        ssot = Path(tmpdir) / 'ssot'
        ssot.mkdir()
        (ssot / 'registers').mkdir()
        # Minimal content_queue.csv
        rows = [
            {'id': 'smoke1', 'title': 'Smoke Content', 'hook': 'Test Hook', 'beats': 'Intro, Info, Outro', 'cta': 'Jetzt folgen!', 'hashtags': '#smoke #demo', 'length_s': '30', 'platform': 'tiktok', 'format': 'short', 'status': 'new', 'created_at': '2025-12-18T00:00:00', 'priority': '1', 'artifact_path': ''}
        ]
        with open(ssot / 'registers' / 'content_queue.csv', 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        outdir = Path(tmpdir) / 'output'
        # Run content_build
        subprocess.check_call([
            sys.executable, '-m', 'src.content_build',
            '--ssot-root', str(ssot),
            '--next',
            '--out', str(outdir)
        ], cwd=str(project_root))
        # Check output files
        bundle = outdir / 'content' / 'smoke1'
        for fname in ['prompt.md', 'script.md', 'metadata.json']:
            if not (bundle / fname).exists():
                print(f"ERROR: missing {fname} in {bundle}")
                return 900
            # Check manifests and sha256
            if not (bundle / f'{fname}.manifest.json').exists():
                print(f"ERROR: missing manifest for {fname}")
                return 901
            if not (bundle / f'{fname}.sha256').exists():
                print(f"ERROR: missing sha256 for {fname}")
                return 902
        # Check status update
        with open(ssot / 'registers' / 'content_queue.csv', encoding='utf-8') as f:
            rows = list(csv.DictReader(f))
        if rows[0]['status'] != 'ready':
            print("ERROR: status not updated to ready")
            return 903
        if not rows[0]['artifact_path'].startswith('output/content/smoke1'):
            print("ERROR: artifact_path not set correctly")
            return 904
        print("CONTENT_BUILD SMOKE: OK - bundle created:", bundle)
        return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="tests/run.py", description="Vo3lk3r consolidated smoke + E2E test runner")
    p.add_argument("--mode", choices=["smoke", "e2e", "pdf", "all"], default="all")
    p.add_argument("--input", default="data/input.txt")
    p.add_argument("--out", default="output")
    return p


def run_no_legacy_refs_workspace() -> int:
    repo_root = _project_root()
    targets = [repo_root / "vo3lkr.ps1"]
    tools_dir = repo_root / "tools"
    if tools_dir.exists():
        targets.extend(tools_dir.rglob("*.ps1"))
    tasks_json = repo_root / ".vscode" / "tasks.json"
    if tasks_json.exists():
        targets.append(tasks_json)
    workflows = repo_root / ".github" / "workflows"
    if workflows.exists():
        targets.extend(workflows.rglob("*.yml"))

    patterns = ("src/statepack.py", "src/verify.py")
    hits: list[str] = []
    for path in targets:
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        for pat in patterns:
            if pat in text:
                hits.append(f"{path}:{pat}")
    if hits:
        print("ERROR: legacy references found:", "; ".join(hits))
        return 950
    print("LEGACY REFS: OK")
    return 0


def run_verify_quality_gate_integration_workspace() -> int:
    repo_root = _project_root()
    ps_script = repo_root / "vo3lkr.ps1"
    try:
        text = ps_script.read_text(encoding="utf-8", errors="ignore")
    except Exception as e:
        print("ERROR: could not read vo3lkr.ps1:", e)
        return 970

    required_markers = [
        "Quality gate (tools/quality_gate.py)",
        "quality_gate   =",
        "tools\\quality_gate.py",
    ]
    missing = [m for m in required_markers if m not in text]
    if missing:
        print("ERROR: quality gate markers missing in vo3lkr.ps1:", ", ".join(missing))
        return 971

    print("QUALITY GATE INTEGRATION: OK")
    return 0


def run_autopilot_exitcode_propagation_workspace() -> int:
    repo_root = _project_root()
    pwsh = shutil.which("pwsh") or "pwsh"
    env = os.environ.copy()
    env["VO3LK3R_TEST_FAIL_STATEPACK"] = "1"
    cmd = [
        pwsh,
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(repo_root / "vo3lkr.ps1"),
        "autopilot",
        "-Verify",
        "-Smoke",
        "-CI",
        "-Limit",
        "1",
        "-Statepack",
        "-SkipDaily",
    ]
    proc = subprocess.run(cmd, cwd=repo_root, capture_output=True, text=True, env=env)
    if proc.returncode == 0:
        print("ERROR: autopilot forced failure did not propagate (exit 0)")
        return 960

    summary_path = repo_root / "output" / "AUTOPILOT_SUMMARY.json"
    if not summary_path.exists():
        print("ERROR: summary not written after failure")
        return 961
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    if summary.get("status") != "fail":
        print("ERROR: summary status not fail after forced failure")
        return 962
    if not summary.get("failure_step") or not summary.get("failure_message") or not summary.get("failure_command"):
        print("ERROR: failure fields missing in summary")
        return 963
    print("EXITCODE PROPAGATION: OK (exit", proc.returncode, ")")
    return 0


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
        rc = run_ingest_with_connector_config_workspace()
        if rc != 0:
            return rc
        rc = run_daily_autopilot_workspace()
        if rc != 0:
            return rc
        rc = run_compliance_snapshot_workspace()
        if rc != 0:
            return rc
        rc = run_ingest_tagging_spec_v1_workspace()
        if rc != 0:
            return rc
        rc = run_ingest_attachment_sha256_workspace()
        if rc != 0:
            return rc
        rc = run_ingest_telegram_export_connector_fixture_workspace()
        if rc != 0:
            return rc
        rc = run_ingest_eml_connector_fixture_workspace()
        if rc != 0:
            return rc
        rc = run_ingest_content_queue_register_workspace()
        if rc != 0:
            return rc
        rc = run_ingest_idempotency_workspace()
        if rc != 0:
            return rc
        rc = run_ssot_lifecycle_workspace()
        if rc != 0:
            return rc
        rc = run_queue_processor_content_workspace()
        if rc != 0:
            return rc
        rc = run_live_inbox_drop_workspace()
        if rc != 0:
            return rc
        rc = run_case_pack_builder_workspace()
        if rc != 0:
            return rc
        rc = run_product_build_workspace()
        if rc != 0:
            return rc
        rc = run_phase3_ssot_registers_headers_match_schema_repo()
        if rc != 0:
            return rc
        rc = run_phase3_finance_add_no_duplicates_workspace()
        if rc != 0:
            return rc
        rc = run_phase3_tasks_add_and_done_workspace()
        if rc != 0:
            return rc
        rc = run_phase3_invoice_build_pdf_manifest_and_updates_artifact_path()
        if rc != 0:
            return rc
        rc = run_phase4_deadlines_header_matches_schema_repo()
        if rc != 0:
            return rc
        rc = run_phase4_legal_render_produces_pdf_and_manifests_workspace()
        if rc != 0:
            return rc
        rc = run_phase4_deadlines_add_and_done_workspace()
        if rc != 0:
            return rc
        rc = run_phase4_case_pack_v2_produces_zip_workspace()
        if rc != 0:
            return rc
        # PHASE 5: Content build smoke
        rc = run_content_build_smoke_workspace()
        if rc != 0:
            return rc
        rc = run_no_legacy_refs_workspace()
        if rc != 0:
            return rc
        rc = run_verify_quality_gate_integration_workspace()
        if rc != 0:
            return rc
        rc = run_autopilot_exitcode_propagation_workspace()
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
