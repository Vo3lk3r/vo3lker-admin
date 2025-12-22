from pathlib import Path
import re

def test_no_legacy_refs():
    """Scan for legacy references to statepack.py or verify.py in tools/, vo3lkr.ps1, tasks.json."""
    repo_root = Path(__file__).resolve().parents[1]
    legacy_patterns = [re.compile(r'statepack\\?\.py', re.I), re.compile(r'verify\\?\.py', re.I)]
    files_to_scan = []

    # Add vo3lkr.ps1
    files_to_scan.append(repo_root / "vo3lkr.ps1")
    # Add tasks.json if present
    vscode_tasks = repo_root / ".vscode" / "tasks.json"
    if vscode_tasks.exists():
        files_to_scan.append(vscode_tasks)
    # Add all .ps1 in tools/
    tools_dir = repo_root / "tools"
    for f in tools_dir.glob("*.ps1"):
        files_to_scan.append(f)

    for file in files_to_scan:
        text = file.read_text(encoding="utf-8", errors="ignore")
        for pat in legacy_patterns:
            assert not pat.search(text), f"Legacy ref found in {file}: {pat.pattern}"
