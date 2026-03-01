from __future__ import annotations
import argparse, fnmatch
from pathlib import Path
from scripts._util import load_json, save_json, sha256_file, is_nonempty_text, norm_glob

def iter_repo_files(repo: Path):
    for p in repo.rglob("*"):
        if p.is_file():
            yield p

def load_freeze_patterns(freeze_file: Path) -> list[str]:
    if not freeze_file.exists():
        return []
    pats = []
    for line in freeze_file.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        # only explicit bullet lines count as freeze patterns
        if not line.startswith("- "):
            continue
        line = line[2:].strip()
        if not line:
            continue
        pats.append(norm_glob(line))
    return pats

def match_any(rel: str, patterns: list[str]) -> bool:
    rel = rel.replace("\\", "/")
    for pat in patterns:
        if fnmatch.fnmatch(rel, pat):
            return True
        if pat.endswith("/**") and rel.startswith(pat[:-3]):
            return True
    return False

def freeze_snapshot(repo: Path, patterns: list[str]) -> dict:
    snap = {}
    for p in iter_repo_files(repo):
        rel = str(p.relative_to(repo)).replace("\\","/")
        if match_any(rel, patterns):
            snap[rel] = sha256_file(p)
    return snap

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    ap.add_argument("--config", default="tools/stability_core/config/stability_config.json")
    ap.add_argument("--mode", choices=["check","init"], default="check")
    args = ap.parse_args()

    repo = Path(args.repo).resolve()
    cfg = load_json(repo / args.config)

    # R1 SSOT
    ssot_ok = True
    missing, empty = [], []
    for f in cfg["ssot_files"]:
        p = repo / f
        if not p.exists():
            ssot_ok = False; missing.append(f)
        elif not is_nonempty_text(p):
            ssot_ok = False; empty.append(f)

    # R2 Freeze
    freeze_file = repo / cfg["freeze_list_file"]
    patterns = load_freeze_patterns(freeze_file)
    freeze_state = repo / cfg["freeze_state_file"]

    freeze_ok = True
    changed = []

    if args.mode == "init":
        snap = freeze_snapshot(repo, patterns)
        save_json(freeze_state, {"version":"1.0","patterns":patterns,"snapshot":snap})
        print("[OK] FREEZE_INIT:", freeze_state)
    else:
        if not freeze_state.exists():
            freeze_ok = False
        else:
            st = load_json(freeze_state)
            old = st.get("snapshot", {})
            new = freeze_snapshot(repo, patterns)
            keys = set(old.keys()) | set(new.keys())
            for k in sorted(keys):
                if old.get(k) != new.get(k):
                    changed.append(k)
            if changed:
                freeze_ok = False

    # R3 Regression
    reg = cfg["regression_checks"]
    reg_ok = True
    reg_missing = []
    if reg.get("local_24x7_exists", True):
        local_root = repo / "tools" / "local_24x7"
        if local_root.exists():
            for rel in reg.get("local_24x7_paths", []):
                if not (repo / rel).exists():
                    reg_ok = False
                    reg_missing.append(rel)
    reports_dir = repo / reg.get("reports_dir","reports/local_24x7")
    try:
        reports_dir.mkdir(parents=True, exist_ok=True)
    except Exception:
        reg_ok = False; reg_missing.append(str(reports_dir))

    print("# STABILITY_CHECK\n")
    print("## R1 SSOT Guard:", "OK" if ssot_ok else "FAIL")
    if missing: print("- missing:", ", ".join(missing))
    if empty: print("- empty/too short:", ", ".join(empty))
    print("\n## R2 Freeze Guard:", "OK" if freeze_ok else "FAIL")
    if args.mode != "init" and not freeze_state.exists():
        print("- baseline missing: run FREEZE_INIT.bat once")
    if changed:
        print("- changed since baseline (blocked):")
        for k in changed[:80]:
            print("  -", k)
    print("\n## R3 Regression Checks:", "OK" if reg_ok else "FAIL")
    if reg_missing: print("- missing:", ", ".join(reg_missing))
    ok = ssot_ok and freeze_ok and reg_ok
    print("\n## RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 2

if __name__ == "__main__":
    raise SystemExit(main())
