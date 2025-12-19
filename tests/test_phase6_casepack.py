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

inventory_mod = import_compliance_module("inventory")
chain_mod = import_compliance_module("chain")

# a) test_inventory_deterministic_relative_paths
def test_inventory_deterministic_relative_paths():
    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)
        (base / "a.txt").write_text("hello", encoding="utf-8")
        (base / "b.txt").write_text("world", encoding="utf-8")
        inv1 = inventory_mod.build_inventory(base, base, debug_paths=False)
        inv2 = inventory_mod.build_inventory(base, base, debug_paths=False)
        assert inv1 == inv2, "Inventory should be deterministic and identical"
        paths = [e["path_rel"] for e in inv1["entries"]]
        for p in paths:
            assert "/" in p and "\\" not in p, f"path_rel must use '/' only: {p}"
            assert ":" not in p and ".." not in p, f"path_rel must not contain drive letters or '..': {p}"

# b) test_chain_detects_tamper
def test_chain_detects_tamper():
    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)
        f = base / "a.txt"
        f.write_text("hello", encoding="utf-8")
        inv = inventory_mod.build_inventory(base, base, debug_paths=False)
        chain = chain_mod.build_chain(inv)
        # Tamper: modify file
        f.write_text("tampered", encoding="utf-8")
        inv2 = inventory_mod.build_inventory(base, base, debug_paths=False)
        ok, reason = chain_mod.verify_chain(inv2, chain)
        assert not ok, f"verify_chain should fail after tampering, got: {reason}"

# c) test_case_pack_zip_contains_inventory_chain_and_manifests
def test_case_pack_zip_contains_inventory_chain_and_manifests():
    import subprocess
    repo_root = Path(__file__).resolve().parents[1]
    ssot = repo_root / "output" / "_test_ssot"
    outdir = repo_root / "output" / "_test_phase6"
    shutil.rmtree(ssot, ignore_errors=True)
    shutil.rmtree(outdir, ignore_errors=True)
    ssot.mkdir(parents=True, exist_ok=True)
    (ssot / "registers").mkdir(exist_ok=True)
    # Minimal legal_cases.csv
    with open(ssot / "registers" / "legal_cases.csv", "w", encoding="utf-8", newline="") as f:
        f.write("id,authority,aktenzeichen,deadline,doc_type,created_at,artifact_path,extra_paths\n")
        f.write("test1,Test Authority,123,2025-12-18,TestType,2025-12-18T00:00:00,,\n")
    # Run case_pack
    subprocess.check_call([
        sys.executable, str(repo_root / "src" / "case_pack.py"),
        "--case-id", "test1", "--ssot-root", str(ssot), "--out", str(outdir)
    ])
    # Find the zip
    zips = list((outdir / "casepacks" / "test1" / "99_EXPORT").glob("*.zip"))
    assert zips, "No export zip found"
    zip_path = zips[0]
    with zipfile.ZipFile(zip_path, "r") as zf:
        names = set(zf.namelist())
    required = {"00_INDEX/inventory.json", "00_INDEX/inventory.manifest.json", "00_INDEX/inventory.manifest.sha256", "00_INDEX/chain.json", "00_INDEX/chain.manifest.json", "00_INDEX/chain.manifest.sha256"}
    found = {n for n in names if any(n.endswith(suf) for suf in required)}
    assert len(found) == len(required), f"Missing compliance files in zip: {required - found}"

# d) test_case_pack_chain_verifies
def test_case_pack_chain_verifies():
    import subprocess
    repo_root = Path(__file__).resolve().parents[1]
    ssot = repo_root / "output" / "_test_ssot"
    outdir = repo_root / "output" / "_test_phase6"
    # Find the zip
    zips = list((outdir / "casepacks" / "test1" / "99_EXPORT").glob("*.zip"))
    assert zips, "No export zip found"
    zip_path = zips[0]
    with zipfile.ZipFile(zip_path, "r") as zf:
        inv = json.loads(zf.read("00_INDEX/inventory.json"))
        chain = json.loads(zf.read("00_INDEX/chain.json"))
    ok, reason = chain_mod.verify_chain(inv, chain)
    assert ok, f"verify_chain failed: {reason}"
