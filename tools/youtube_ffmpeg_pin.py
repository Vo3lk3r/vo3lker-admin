from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _resolve_ffmpeg(repo_root: Path) -> tuple[str, str]:
    sys_ffmpeg = shutil.which("ffmpeg")
    if sys_ffmpeg:
        return ("system", str(Path(sys_ffmpeg).resolve()))
    try:
        from imageio_ffmpeg import get_ffmpeg_exe  # type: ignore

        exe = get_ffmpeg_exe()
        if exe:
            return ("imageio_ffmpeg", str(Path(exe).resolve()))
    except Exception:
        pass
    return ("missing", "")


def main() -> int:
    parser = argparse.ArgumentParser(description="Pin ffmpeg path into autopilot env script.")
    parser.add_argument("--env-out", default="output/autopilot/ffmpeg_env.ps1")
    parser.add_argument("--json-out", default="output/autopilot/ffmpeg_pin.json")
    args = parser.parse_args()

    root = _repo_root()
    source, path = _resolve_ffmpeg(root)
    payload = {"source": source, "ffmpeg_path": path, "pinned": bool(path)}
    env_out = root / args.env_out
    env_out.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    if path:
        escaped = path.replace("'", "''")
        lines.append(f"$env:IMAGEIO_FFMPEG_EXE='{escaped}'")
        lines.append(f"$env:FFMPEG_BINARY='{escaped}'")
    env_out.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    json_out = root / args.json_out
    json_out.parent.mkdir(parents=True, exist_ok=True)
    json_out.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False))
    return 0 if payload["pinned"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
