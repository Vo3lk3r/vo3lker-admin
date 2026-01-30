import json
import shutil
from datetime import datetime
from pathlib import Path


def create_backup():
    """
    Creates a timestamped backup of critical ecosystem data and configurations.
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_root = Path("backups") / f"snapshot_{timestamp}"
    backup_root.mkdir(parents=True, exist_ok=True)

    # Folders to backup
    folders_to_backup = ["data", "logs", "config", "eval/results", "docs/workflows"]

    # Files to backup
    files_to_backup = [".env", "AGENTS.md", "src/config.py", "pyproject.toml"]

    print(f"--- Starting Ecosystem Snapshot Backup: {timestamp} ---")

    # Backup folders
    for folder in folders_to_backup:
        src = Path(folder)
        if src.exists():
            dst = backup_root / folder
            dst.parent.mkdir(parents=True, exist_ok=True)
            if src.is_dir():
                shutil.copytree(src, dst, dirs_exist_ok=True)
                print(f"Backed up folder: {folder}")
            else:
                shutil.copy2(src, dst)
                print(f"Backed up file (as folder entry): {folder}")

    # Backup files
    for file in files_to_backup:
        src = Path(file)
        if src.exists():
            dst = backup_root / file
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            print(f"Backed up file: {file}")

    # Create a manifest
    manifest = {
        "timestamp": timestamp,
        "version": "1.0",
        "description": "Ecosystem Snapshot",
        "backed_up_items": folders_to_backup + files_to_backup,
    }
    with open(backup_root / "manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)

    print(f"\n✅ Backup completed successfully at: {backup_root.absolute()}")
    return backup_root


if __name__ == "__main__":
    create_backup()
