from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _ffmpeg_runtime_available(root: Path) -> tuple[bool, str]:
    if shutil.which("ffmpeg"):
        return True, "system_path"
    pin_path = root / "output" / "autopilot" / "ffmpeg_pin.json"
    if pin_path.exists():
        try:
            payload = json.loads(pin_path.read_text(encoding="utf-8"))
            if bool(payload.get("pinned")):
                return True, "pinned_env"
        except Exception:
            pass
    try:
        from imageio_ffmpeg import get_ffmpeg_exe

        exe = get_ffmpeg_exe()
        if exe:
            return True, "imageio_ffmpeg"
    except Exception:
        pass
    return False, "missing"


def _build() -> dict:
    root = _repo_root()
    ffmpeg_ok, ffmpeg_source = _ffmpeg_runtime_available(root)
    executables = {
        "ffmpeg": ffmpeg_ok,
        "yt-dlp": bool(shutil.which("yt-dlp")),
        "node": bool(shutil.which("node")),
        "npm": bool(shutil.which("npm")),
        "whisper-cli": bool(shutil.which("whisper")),
    }
    python_modules = {
        "duckdb": bool(importlib.util.find_spec("duckdb")),
        "pyloudnorm": bool(importlib.util.find_spec("pyloudnorm")),
        "yt_dlp": bool(importlib.util.find_spec("yt_dlp")),
        "whisper": bool(importlib.util.find_spec("whisper")),
        "faster_whisper": bool(importlib.util.find_spec("faster_whisper")),
    }
    recommendations = []
    if not executables["ffmpeg"]:
        recommendations.append("ffmpeg not found in PATH; use imageio_ffmpeg fallback or install system ffmpeg")
    if not python_modules["yt_dlp"]:
        recommendations.append("install yt-dlp for benchmark/media metadata ingestion")
    if not python_modules["pyloudnorm"]:
        recommendations.append("install pyloudnorm for stricter loudness checks")
    if not python_modules["whisper"] and not python_modules["faster_whisper"]:
        recommendations.append("add whisper/faster-whisper for better caption alignment")
    return {
        "executables": executables,
        "python_modules": python_modules,
        "ffmpeg_source": ffmpeg_source,
        "recommendations": recommendations,
    }


def _write_md(path: Path, payload: dict) -> None:
    lines = ["# Tooling Audit", ""]
    lines.append("## Executables")
    for k, v in payload["executables"].items():
        lines.append(f"- {k}: {'installed' if v else 'missing'}")
    lines.extend(["", "## Python Modules"])
    for k, v in payload["python_modules"].items():
        lines.append(f"- {k}: {'installed' if v else 'missing'}")
    lines.extend(["", "## Recommendations"])
    for rec in payload["recommendations"]:
        lines.append(f"- {rec}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit useful free tools/modules for YouTube factory.")
    parser.add_argument("--json-out", default="output/autopilot/tooling_audit.json")
    parser.add_argument("--md-out", default="output/autopilot/tooling_audit.md")
    args = parser.parse_args()

    root = _repo_root()
    payload = _build()
    json_path = root / args.json_out
    md_path = root / args.md_out
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(md_path, payload)
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
