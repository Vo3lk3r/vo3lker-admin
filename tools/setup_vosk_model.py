from __future__ import annotations

import argparse
import json
import urllib.request
import zipfile
from pathlib import Path

DEFAULT_URL = "https://alphacephei.com/vosk/models/vosk-model-small-de-0.15.zip"


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description="Download and register a local Vosk model for transcription.")
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--models-dir", default="models")
    parser.add_argument("--env-out", default="output/autopilot/youtube_env.ps1")
    args = parser.parse_args()

    root = _repo_root()
    models_dir = root / args.models_dir
    models_dir.mkdir(parents=True, exist_ok=True)
    zip_name = Path(args.url).name
    zip_path = models_dir / zip_name

    if not zip_path.exists():
        urllib.request.urlretrieve(args.url, zip_path)  # nosec B310

    with zipfile.ZipFile(zip_path, "r") as zf:
        top_dirs = sorted({name.split("/", 1)[0] for name in zf.namelist() if "/" in name})
        zf.extractall(models_dir)
    model_dir = models_dir / (top_dirs[0] if top_dirs else zip_name.replace(".zip", ""))

    env_path = root / args.env_out
    env_path.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    if env_path.exists():
        lines = env_path.read_text(encoding="utf-8").splitlines()
    lines = [ln for ln in lines if "VOSK_MODEL_PATH" not in ln]
    escaped_model_dir = str(model_dir).replace("'", "''")
    lines.append(f"$env:VOSK_MODEL_PATH='{escaped_model_dir}'")
    env_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(
        json.dumps(
            {
                "status": "ok",
                "model_dir": str(model_dir),
                "zip_path": str(zip_path),
                "env_out": str(env_path),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
