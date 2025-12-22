import os
import re
import json
import time
import shutil
import zipfile
import subprocess
from pathlib import Path
import importlib.util
import sys


def debug_dir(p: Path) -> str:
    if not p.exists():
        return f"{p} (dir missing)"
    try:
        return "\n".join(sorted([x.name for x in p.iterdir()]))
    except Exception as e:
        return f"{p} (dir unreadable: {e})"


def import_compliance_module(mod_name: str):
    repo_root = Path(__file__).resolve().parents[1]
    mod_path = repo_root / "src" / "compliance" / f"{mod_name}.py"
    if not mod_path.is_file():
        raise FileNotFoundError(f"Compliance module not found: {mod_path}")
    spec = importlib.util.spec_from_file_location(mod_name, str(mod_path))
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


# If you want to ensure chain module is importable at test time:
chain_mod = import_compliance_module("chain")


def run_cli(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess:
    """
    Run CLI robustly. On failure, raise with stdout/stderr for debugging.
    """
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        text=True,
        capture_output=True
    )
    if proc.returncode != 0:
        raise AssertionError(
            "compliance_snapshot CLI failed\n"
            f"returncode={proc.returncode}\n"
            f"cmd={cmd}\n"
            f"cwd={cwd}\n"
            f"--- stdout ---\n{proc.stdout}\n"
            f"--- stderr ---\n{proc.stderr}\n"
        )
    return proc


def test_compliance_snapshot_builds_index_chain_and_verifies():
    repo_root = Path(__file__).resolve().parents[1]
    sandbox = (repo_root / "output" / "_test_phase6").resolve()
    ssot_dir = (repo_root / "output" / "_test_ssot").resolve()
    exports = (repo_root / "output" / "_test_exports").resolve()

    shutil.rmtree(sandbox, ignore_errors=True)
    shutil.rmtree(ssot_dir, ignore_errors=True)
    shutil.rmtree(exports, ignore_errors=True)

    sandbox.mkdir(parents=True, exist_ok=True)
    ssot_dir.mkdir(parents=True, exist_ok=True)
    exports.mkdir(parents=True, exist_ok=True)

    # 1) Minimalen SSOT-Registereintrag erzeugen
    register = ssot_dir / "legal_cases.csv"
    # Use absolute path for CasePack in register
    casepack_dir = sandbox / "cases" / "TEST-001"
    register.write_text(
        "case_id,date,path\n"
        f"TEST-001,2025-12-20,{casepack_dir.as_posix()}\n",
        encoding="utf-8"
    )

    # 2) Minimalen CasePack erzeugen
    index_dir = casepack_dir / "00_INDEX"
    index_dir.mkdir(parents=True, exist_ok=True)

    # index.json
    index_json_path = index_dir / "index.json"
    index_json_path.write_text(json.dumps([{"path_rel": "foo.txt", "meta": {}}]), encoding="utf-8")

    # Windows FS latency guard (optional)
    time.sleep(0.05)

    assert index_dir.exists(), (
        "00_INDEX fehlt.\n"
        f"cwd={os.getcwd()}\n"
        f"index_dir={index_dir}\n"
    )
    assert index_json_path.is_file(), (
        "index.json fehlt unmittelbar vor CLI-Aufruf.\n"
        f"cwd={os.getcwd()}\n"
        f"index_json={index_json_path}\n"
        f"index_dir_listing:\n{debug_dir(index_dir)}\n"
    )

    # chain.json
    (index_dir / "chain.json").write_text(json.dumps({"chain": ["foo.txt"]}), encoding="utf-8")

    # inventory.json
    (index_dir / "inventory.json").write_text(
        json.dumps([{"file": "foo.txt", "sha256": "dummyhash"}]),
        encoding="utf-8"
    )

    # 3) compliance_snapshot.py aufrufen
    cmd = [
        sys.executable,
        str((repo_root / "src" / "compliance_snapshot.py").resolve()),
        "--ssot-root", str(ssot_dir),
        "--from", "2025-12-20",
        "--to", "2025-12-20",
        "--out", str(exports),
        "--zip",
    ]
    run_cli(cmd, cwd=repo_root)

    # 4) ZIP finden und prüfen
    # Primary expected layout
    zips = list(exports.glob("*/99_EXPORT/COMPLIANCE_*.zip"))
    # Fallback: in case export path changes
    if not zips:
        zips = list(exports.rglob("COMPLIANCE_*.zip"))

    assert zips, f"No compliance zip found.\nexports_listing:\n{debug_dir(exports)}"
    zip_path = sorted(zips)[0]

    with zipfile.ZipFile(zip_path, "r") as zf:
        names = set(zf.namelist())

    required_suffixes = {
        "00_INDEX/COMPLIANCE_INDEX.md",
        "00_INDEX/FILE_INVENTORY.csv",
        "00_INDEX/compliance.manifest.json",
        "00_INDEX/compliance.manifest.sha256",
    }

    found = {s for s in required_suffixes if any(n.endswith(s) for n in names)}
    missing = required_suffixes - found
    assert not missing, f"Missing compliance files in zip: {missing}\nzip={zip_path}\n"

    # Privacy checks: no absolute paths in COMPLIANCE_INDEX.md
    index_md_name = next(n for n in names if n.endswith("00_INDEX/COMPLIANCE_INDEX.md"))
    with zipfile.ZipFile(zip_path, "r") as zf:
        index_md = zf.read(index_md_name).decode("utf-8", errors="replace")

    assert not re.search(r"[A-Za-z]:\\\\", index_md), "COMPLIANCE_INDEX.md must not leak Windows absolute paths"
    assert not re.search(r"^\\\\[^\\]+\\\\", index_md, re.MULTILINE), "COMPLIANCE_INDEX.md must not leak UNC paths"
    assert not re.search(r"^/(Users|home|var|etc)/", index_md, re.MULTILINE), "COMPLIANCE_INDEX.md must not leak Unix absolute paths"
    assert not re.search(r"\bpath_abs\b(:| )", index_md), "COMPLIANCE_INDEX.md must not contain path_abs fields"


def test_compliance_index_md_privacy_regression():
    """Regression: colons in text are allowed, but absolute paths are not."""
    good = (
        "# COMPLIANCE SNAPSHOT\n"
        "Generated at: 2025-12-21T22:42:35\n"
        "SSOT root: output/_test_ssot\n"
        "- foo: bar\n"
    )
    assert not re.search(r"[A-Za-z]:\\\\", good)
    assert not re.search(r"^\\\\[^\\]+\\\\", good, re.MULTILINE)
    assert not re.search(r"^/(Users|home|var|etc)/", good, re.MULTILINE)
    assert not re.search(r"\bpath_abs\b(:| )", good)

    bad_win = good + "\nC:\\Users\\volke\\secret.txt\n"
    assert re.search(r"[A-Za-z]:\\", bad_win)

    bad_unc = good + "\n\\\\server\\share\\file.txt\n"
    assert re.search(r"^\\\\[^\\]+\\", bad_unc, re.MULTILINE), "COMPLIANCE_INDEX.md must not leak UNC paths"

    bad_unix = good + "\n/home/secret/file.txt\n"
    assert re.search(r"^/(Users|home|var|etc)/", bad_unix, re.MULTILINE)

    bad_field = good + "\npath_abs: /home/secret/file.txt\n"
    assert re.search(r"\bpath_abs\b(:| )", bad_field)
