from __future__ import annotations

import argparse
import datetime
import json
import re
import shutil
from pathlib import Path
from typing import Any

BEGIN_TPL = "<!-- VO3LK3R:BEGIN {id} -->"
END_TPL = "<!-- VO3LK3R:END {id} -->"


def read_text(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="ignore")


def write_text(p: Path, s: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding="utf-8")


def read_json(p: Path) -> dict[str, Any]:
    return json.loads(read_text(p))


def ts() -> str:
    return datetime.datetime.now().strftime("%Y%m%d_%H%M%S")


def autopilot_off(repo_root: Path) -> bool:
    return (repo_root / "AUTOPILOT_OFF").exists()


def backup_file(repo_root: Path, backup_dir_rel: str, target_rel: str) -> Path:
    bdir = repo_root / backup_dir_rel
    bdir.mkdir(parents=True, exist_ok=True)
    safe_name = target_rel.replace("/", "__").replace("\\", "__")
    return bdir / f"{safe_name}.{ts()}.bak"


def normalize_newlines(s: str) -> str:
    s = s.replace("\r\n", "\n").replace("\r", "\n")
    return s


def wrap_section(sec_id: str, content: str) -> str:
    content = content.strip("\n")
    return f"{BEGIN_TPL.format(id=sec_id)}\n{content}\n{END_TPL.format(id=sec_id)}\n"


def upsert_section(doc: str, sec_id: str, sec_block: str) -> tuple[str, bool]:
    # returns new_doc, changed
    begin = re.escape(BEGIN_TPL.format(id=sec_id))
    end = re.escape(END_TPL.format(id=sec_id))
    pattern = re.compile(rf"{begin}\n.*?\n{end}\n?", re.DOTALL)
    if pattern.search(doc):
        new_doc = pattern.sub(sec_block, doc, count=1)
        return new_doc, (new_doc != doc)
    return doc, False


def insert_before_heading(doc: str, heading: str, insert_text: str) -> tuple[str, bool]:
    # find first occurrence of heading on its own line
    lines = doc.split("\n")
    for i, line in enumerate(lines):
        if line.strip() == heading.strip():
            # insert above
            new_lines = lines[:i] + [insert_text.rstrip("\n")] + [""] + lines[i:]
            new_doc = "\n".join(new_lines)
            return new_doc, True
    return doc, False


def ensure_trailing_newline(s: str) -> str:
    return s if s.endswith("\n") else s + "\n"


def apply_target(
    repo_root: Path, sections_dir: Path, backup_dir_rel: str, target: dict[str, Any], dry_run: bool
) -> dict[str, Any]:
    rel_file = target["file"]
    file_path = repo_root / rel_file
    if not file_path.exists():
        return {"file": rel_file, "status": "missing"}

    original = normalize_newlines(read_text(file_path))
    doc = original
    changed_any = False
    inserted_any = False

    for sec in target.get("sections", []):
        sec_id = str(sec["id"])
        sec_path = sections_dir / str(sec["path"])
        if not sec_path.exists():
            return {"file": rel_file, "status": "section_missing", "section": str(sec["path"])}

        sec_content = normalize_newlines(read_text(sec_path))
        sec_block = wrap_section(sec_id, sec_content)

        # try update existing section
        doc2, changed = upsert_section(doc, sec_id, sec_block)
        doc = doc2
        changed_any = changed_any or changed

        # if not present, insert before heading
        if not changed and (BEGIN_TPL.format(id=sec_id) not in doc):
            heading = target.get("insert_before_heading")
            if heading:
                doc3, inserted = insert_before_heading(doc, heading, sec_block)
                doc = doc3
                inserted_any = inserted_any or inserted
                changed_any = changed_any or inserted
            else:
                # append
                doc = ensure_trailing_newline(doc) + "\n" + sec_block
                changed_any = True

    if not changed_any:
        return {"file": rel_file, "status": "noop"}

    # backup + write
    if autopilot_off(repo_root):
        return {"file": rel_file, "status": "blocked_autopilot_off"}

    bak = backup_file(repo_root, backup_dir_rel, rel_file)
    if not dry_run:
        shutil.copy2(str(file_path), str(bak))
        write_text(file_path, ensure_trailing_newline(doc))

    return {
        "file": rel_file,
        "status": "updated" if not dry_run else "would_update",
        "backup": str(bak),
        "changed": changed_any,
        "inserted": inserted_any,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config/doc_sync.json")
    ap.add_argument("--apply", action="store_true", help="Write changes (default is dry-run).")
    args = ap.parse_args()

    cfg_path = Path(args.config)
    if not cfg_path.exists():
        print("[SETUP] Missing config/doc_sync.json. Copy from config/doc_sync.example.json")
        return 2

    cfg = read_json(cfg_path)
    repo_root = Path(str(cfg["repo_root"]))
    backup_dir = str(cfg.get("backup_dir", "docs/_backups"))
    sections_dir = repo_root / str(cfg.get("sections_dir", "sections"))

    dry_run = not args.apply

    results = []
    for t in cfg.get("targets", []):
        results.append(apply_target(repo_root, sections_dir, backup_dir, t, dry_run=dry_run))

    out = {"run_at": datetime.datetime.now().isoformat(), "dry_run": dry_run, "results": results}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    # also write run log
    runlog = repo_root / "docs" / "_doc_sync_runs"
    runlog.mkdir(parents=True, exist_ok=True)
    (runlog / f"doc_sync_{ts()}.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
