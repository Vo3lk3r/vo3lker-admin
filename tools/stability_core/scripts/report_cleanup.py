#!/usr/bin/env python3
from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List

DEFAULT_FILES = [
    "reports/stability_core/MIRROR_POLICY_DONE.md",
    "reports/stability_core/MIRROR_POLICY_DE.md",
]

CTRL_RE = re.compile(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]")
LONE_CR_RE = re.compile(r"\r(?!\n)")
ESCAPED_WIN_PATH_RE = re.compile(r"C:\\\\[^\s\)]*")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Safe report cleanup with audit logs")
    p.add_argument("--repo", required=True, help="Absolute repo path")
    p.add_argument(
        "--files",
        default="",
        help="Comma-separated relative file paths (optional)",
    )
    p.add_argument(
        "--normalize-escaped-paths",
        action="store_true",
        help="Normalize escaped Windows paths (C\\\\Users -> C\\Users)",
    )
    return p.parse_args()


def normalize_escaped_paths(text: str) -> tuple[str, int]:
    matches = ESCAPED_WIN_PATH_RE.findall(text)
    if not matches:
        return text, 0
    unique = sorted(set(matches), key=len, reverse=True)
    out = text
    for m in unique:
        out = out.replace(m, m.replace("\\\\", "\\"))
    return out, len(matches)


def clean_text(text: str, normalize_paths: bool) -> tuple[str, Dict[str, int]]:
    counts: Dict[str, int] = {
        "TAB": text.count("\t"),
        "LONE_CR": len(LONE_CR_RE.findall(text)),
        "OTHER_CTRL": len(CTRL_RE.findall(text)),
        "ESCAPED_PATH_MATCHES": 0,
    }

    clean = text.replace("\t", " ")
    clean = LONE_CR_RE.sub("", clean)
    clean = CTRL_RE.sub("", clean)

    if normalize_paths:
        clean, path_matches = normalize_escaped_paths(clean)
        counts["ESCAPED_PATH_MATCHES"] = path_matches

    return clean, counts


def per_file_log_path(log_dir: Path, ts: str, file_path: Path) -> Path:
    safe_name = file_path.name.replace(" ", "_")
    return log_dir / f"{ts}__{safe_name}__cleanup.md"


def write_text_crlf(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", newline="\r\n")


def main() -> int:
    args = parse_args()
    repo = Path(args.repo).resolve()

    files: List[str]
    if args.files.strip():
        files = [x.strip() for x in args.files.split(",") if x.strip()]
    else:
        files = DEFAULT_FILES.copy()

    log_dir = repo / "reports" / "stability_core" / "cleanup_logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    ts = datetime.now().strftime("%Y-%m-%d__%H%M%S")
    summary_lines: List[str] = [
        "# Report Cleanup Summary",
        f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"Repo: {repo}",
        f"NormalizeEscapedPaths: {args.normalize_escaped_paths}",
        "",
        "## Results",
    ]

    had_error = False

    for rel in files:
        path = (repo / rel).resolve()
        if not path.exists() or not path.is_file():
            had_error = True
            summary_lines.append(f"- ERROR {rel}: file missing")
            continue

        try:
            raw = path.read_bytes()
            text = raw.decode("utf-8", errors="replace")

            before_len = len(text)
            cleaned, counts = clean_text(text, args.normalize_escaped_paths)
            after_len = len(cleaned)
            changed = cleaned != text

            if changed:
                write_text_crlf(path, cleaned)

            file_log = per_file_log_path(log_dir, ts, path)
            log_lines = [
                "# Report Cleanup File Log",
                f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                f"File: {path}",
                f"Changed: {changed}",
                "",
                "## Counts (before)",
                f"- TAB: {counts['TAB']}",
                f"- LONE_CR: {counts['LONE_CR']}",
                f"- OTHER_CTRL: {counts['OTHER_CTRL']}",
                f"- ESCAPED_PATH_MATCHES: {counts['ESCAPED_PATH_MATCHES']}",
                "",
                "## Length",
                f"- before_chars: {before_len}",
                f"- after_chars: {after_len}",
                "",
                "## Rules applied",
                "- TAB -> single space",
                "- lone CR (not part of CRLF) -> removed",
                "- other ASCII control chars -> removed",
                f"- normalize escaped windows paths flag: {args.normalize_escaped_paths}",
            ]
            write_text_crlf(file_log, "\n".join(log_lines))

            summary_lines.append(
                f"- OK {rel}: changed={changed}, tab={counts['TAB']}, lone_cr={counts['LONE_CR']}, other_ctrl={counts['OTHER_CTRL']}, escaped_path_matches={counts['ESCAPED_PATH_MATCHES']}"
            )
        except Exception as exc:  # pragma: no cover
            had_error = True
            summary_lines.append(f"- ERROR {rel}: {exc}")

    summary_path = log_dir / f"{ts}__SUMMARY.md"
    write_text_crlf(summary_path, "\n".join(summary_lines))

    print(f"SUMMARY_LOG={summary_path}")
    return 1 if had_error else 0


if __name__ == "__main__":
    sys.exit(main())