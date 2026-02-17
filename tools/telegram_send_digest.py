from __future__ import annotations

import argparse
from pathlib import Path

try:
    from tools.telegram_runtime import send_telegram_message
except ModuleNotFoundError:
    from telegram_runtime import send_telegram_message


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _extract_digest(path: Path, max_lines: int = 24) -> str:
    if not path.exists():
        return f"⚠️ Digest fehlt: {path.as_posix()}"
    lines = [ln.rstrip() for ln in path.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip()]
    selected = lines[:max_lines]
    return "\n".join(selected)


def main() -> int:
    parser = argparse.ArgumentParser(description="Send morning digest to Telegram.")
    parser.add_argument("--digest", default="output/autopilot/morning_digest.md")
    parser.add_argument("--prefix", default="📬 Morning Digest")
    parser.add_argument("--max-lines", type=int, default=24)
    args = parser.parse_args()

    root = _repo_root()
    digest_path = root / args.digest
    body = _extract_digest(digest_path, max_lines=max(8, int(args.max_lines)))
    text = f"{args.prefix}\n\n{body}"
    result = send_telegram_message(text)
    print({"sent": bool(result.get("ok")), "digest": str(digest_path), "ok": bool(result.get("ok"))})
    return 0 if result.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
