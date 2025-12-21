
import os
import shutil
import tempfile
import json
import zipfile
from pathlib import Path
import sys
import importlib.util

def debug_dir(p: Path) -> str:
    if not p.exists():
        return f"{p} (dir missing)"
    return "\n".join(sorted([x.name for x in p.iterdir()]))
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
    ssot_dir = repo_root / "output" / "_test_ssot"
    exports = repo_root / "output" / "_test_exports"
    shutil.rmtree(sandbox, ignore_errors=True)
    shutil.rmtree(ssot_dir, ignore_errors=True)
    shutil.rmtree(exports, ignore_errors=True)
    sandbox.mkdir(parents=True, exist_ok=True)
    ssot_dir.mkdir(parents=True, exist_ok=True)
    exports.mkdir(parents=True, exist_ok=True)

    # 1. Minimalen SSOT-Registereintrag erzeugen
    register = ssot_dir / "legal_cases.csv"
    with register.open("w", encoding="utf-8", newline="") as f:
        f.write("case_id,date,path\n")
        f.write("TEST-001,2025-12-20,../output/_test_phase6/cases/TEST-001\n")

    # 2. Minimalen CasePack erzeugen
    casepack_dir = sandbox / "cases" / "TEST-001"
    (casepack_dir / "00_INDEX").mkdir(parents=True, exist_ok=True)
    # index.json
    index_data = [{"path_rel": "foo.txt", "meta": {}}]
    index_json_path = casepack_dir / "00_INDEX" / "index.json"
    with index_json_path.open("w", encoding="utf-8") as f:
        json.dump(index_data, f)
        f.flush()
        os.fsync(f.fileno())
    import time
    time.sleep(0.1)
    # Debug-Checks: Existenz von index.json und Verzeichnis vor CLI-Aufruf
    assert index_json_path.parent.exists(), (
        "00_INDEX fehlt.\n"
        f"cwd={os.getcwd()}\n"
        f"index_dir={index_json_path.parent}\n"
    )
    assert index_json_path.is_file(), (
        "index.json fehlt unmittelbar vor CLI-Aufruf.\n"
        f"cwd={os.getcwd()}\n"
        f"index_json={index_json_path}\n"
        f"index_dir_listing:\n{debug_dir(index_json_path.parent)}\n"
    )

    # Debug-Checks: Existenz von index.json und Verzeichnis vor CLI-Aufruf
    from pathlib import Path
    import os
    def debug_dir(p: Path) -> str:
        if not p.exists():
            return f"{p} (dir missing)"
        return "\n".join(sorted([x.name for x in p.iterdir()]))

    assert index_json_path.parent.exists(), (
        "00_INDEX fehlt.\n"
        f"cwd={os.getcwd()}\n"
        f"index_dir={index_json_path.parent}\n"
    )

    assert index_json_path.is_file(), (
        "index.json fehlt unmittelbar vor CLI-Aufruf.\n"
        f"cwd={os.getcwd()}\n"
        f"index_json={index_json_path}\n"
        f"index_dir_listing:\n{debug_dir(index_json_path.parent)}\n"
    )
    # chain.json
    chain_data = {"chain": ["foo.txt"]}
    with (casepack_dir / "00_INDEX" / "chain.json").open("w", encoding="utf-8") as f:
        json.dump(chain_data, f)
    # inventory.json
    inventory_data = [{"file": "foo.txt", "sha256": "dummyhash"}]
    with (casepack_dir / "00_INDEX" / "inventory.json").open("w", encoding="utf-8") as f:
        json.dump(inventory_data, f)

    # 3. compliance_snapshot.py aufrufen
    cmd = [
        sys.executable,
        str(repo_root / "src" / "compliance_snapshot.py"),
        "--ssot-root",
        str(ssot_dir),
        "--from",
        "2025-12-20",
        "--to",
        "2025-12-20",
        "--out",
        str(exports),
        "--zip",
    ]
    subprocess.run(cmd, check=True, cwd=str(repo_root))

    # 4. ZIP finden und prüfen
    zips = list(exports.glob("*/99_EXPORT/COMPLIANCE_*.zip"))
    assert zips, "No compliance zip found"
    zip_path = zips[0]
    with zipfile.ZipFile(zip_path, "r") as zf:
        names = set(zf.namelist())
    required_suffixes = [
        "00_INDEX/COMPLIANCE_INDEX.md",
        "00_INDEX/FILE_INVENTORY.csv",
        "00_INDEX/compliance.manifest.json",
        "00_INDEX/compliance.manifest.sha256"
    ]
    found = {s for s in required_suffixes if any(n.endswith(s) for n in names)}
    assert found == set(required_suffixes), f"Missing compliance files in zip: {set(required_suffixes) - found}"
    # Privacy: COMPLIANCE_INDEX.md darf keine absoluten Pfade enthalten (aber ':' in normalem Text ist erlaubt)
    import re
    index_md_name = next(n for n in names if n.endswith("00_INDEX/COMPLIANCE_INDEX.md"))
    with zipfile.ZipFile(zip_path, "r") as zf:
        index_md = zf.read(index_md_name).decode("utf-8")
    # Windows absolute path
    assert not re.search(r"[A-Za-z]:\\\\", index_md), "COMPLIANCE_INDEX.md must not leak Windows absolute paths"
    # UNC path
    assert not re.search(r"^\\\\[^\\]+\\\\", index_md, re.MULTILINE), "COMPLIANCE_INDEX.md must not leak UNC paths"
    # Unix absolute path
    assert not re.search(r"^/(Users|home|var|etc)/", index_md, re.MULTILINE), "COMPLIANCE_INDEX.md must not leak Unix absolute paths"
    # path_abs field
    assert not re.search(r"path_abs(:| )", index_md), "COMPLIANCE_INDEX.md must not contain path_abs fields"

def test_compliance_index_md_privacy_regression():
    """Regression: Colons in text are allowed, but absolute paths are not."""
    import re
    # Should pass: colons in text
    good = """# COMPLIANCE SNAPSHOT\nGenerated at: 2025-12-21T22:42:35\nSSOT root: output/_test_ssot\n- foo: bar\n"""
    assert not re.search(r"[A-Za-z]:\\\\", good)
    assert not re.search(r"^\\\\[^\\]+\\\\", good, re.MULTILINE)
    assert not re.search(r"^/(Users|home|var|etc)/", good, re.MULTILINE)
    assert not re.search(r"path_abs(:| )", good)
    # Should fail: Windows path
    bad_win = good + "\nC:\\Users\\volke\\secret.txt\n"
    assert re.search(r"[A-Za-z]:\\", bad_win)
    # Should fail: UNC path
    bad_unc = good + "\n\\\\server\\share\\file.txt\n"
    assert re.search(r"^\\\\[^\\]+\\", bad_unc, re.MULTILINE), "COMPLIANCE_INDEX.md must not leak UNC paths"
    # Should fail: Unix path
    bad_unix = good + "\n/home/secret/file.txt\n"
    assert re.search(r"^/(Users|home|var|etc)/", bad_unix, re.MULTILINE)
    # Should fail: path_abs field
    bad_field = good + "\npath_abs: /home/secret/file.txt\n"
    assert re.search(r"path_abs(:| )", bad_field)
