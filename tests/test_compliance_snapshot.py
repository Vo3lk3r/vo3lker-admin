import os
import shutil
import tempfile
import json
import zipfile
from pathlib import Path
import sys
import importlib.util

def import_compliance_module(mod_name):
    repo_root = Path(__file__).resolve().parents[1]
    mod_path = repo_root / "src" / "compliance" / f"{mod_name}.py"
    spec = importlib.util.spec_from_file_location(mod_name, str(mod_path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

chain_mod = import_compliance_module("chain")

def test_compliance_snapshot_builds_index_chain_and_verifies():
    repo_root = Path(__file__).resolve().parents[1]
    sandbox = repo_root / "output" / "_test_phase6"
    exports = repo_root / "output" / "_test_exports"
    shutil.rmtree(sandbox, ignore_errors=True)
    shutil.rmtree(exports, ignore_errors=True)
    sandbox.mkdir(parents=True, exist_ok=True)
    exports.mkdir(parents=True, exist_ok=True)
    # Create fake casepack zips
    cases_dir = sandbox / "cases" / "testcase"
    cases_dir.mkdir(parents=True, exist_ok=True)
    for i in range(2):
        zipname = f"CASEPACK_testcase_2025-12-18_2207{i:02d}.zip"
        zippath = cases_dir / zipname
        with zipfile.ZipFile(zippath, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("dummy.txt", f"dummy {i}")
    # Run compliance_snapshot
    cmd = [sys.executable, str(repo_root / "src" / "compliance_snapshot.py"),
           "--ssot-root", str(repo_root / "01_SYSTEM"), "--case-id", "testcase", "--out", str(exports)]
    assert os.system(" ".join(cmd)) == 0, "compliance_snapshot CLI failed"
    # Find compliance zip
    zips = list(exports.glob("COMPLIANCE_testcase_*.zip"))
    assert zips, "No compliance zip found"
    zip_path = zips[0]
    with zipfile.ZipFile(zip_path, "r") as zf:
        names = set(zf.namelist())
    required = {"index.json", "index.manifest.json", "index.manifest.sha256", "chain.json", "chain.manifest.json", "chain.manifest.sha256"}
    found = {n for n in names if n in required}
    assert found == required, f"Missing compliance files in zip: {required - found}"
    # Extract index+chain and verify
    with zipfile.ZipFile(zip_path, "r") as zf:
        index = json.loads(zf.read("index.json"))
        chain = json.loads(zf.read("chain.json"))
    ok, reason = chain_mod.verify_chain({"entries": index}, chain)
    assert ok, f"verify_chain failed: {reason}"
    # Privacy: index paths are relative
    for entry in index:
        p = entry["path_rel"]
        assert ":" not in p and "\\" not in p, f"index path_rel must be relative: {p}"
