"""Scan and optionally sanitize files for problematic Unicode characters.

The script searches the repository for characters that should be normalized
(e.g. fancy quotes or non-breaking spaces). By default it only reports
findings; with --apply it also rewrites files using safe replacements.
"""
from __future__ import annotations

import argparse
import pathlib
from typing import Iterable

REPLACEMENTS = {
    "–": "-",  # en-dash
    "—": "-",  # em-dash
    # Note: "‑" (U+2011, non-breaking hyphen) is mapped to a regular hyphen.
    # This may change layout behavior since non-breaking hyphens prevent line
    # breaks in compound words. Consider reviewing instances before applying.
    "‑": "-",  # non-breaking hyphen
    "→": "->",
    "←": "<-",
    "’": "'",
    "‘": "'",
    "“": '"',
    "”": '"',
    "…": "...",
    "\u00A0": " ",  # non-breaking space
    "\u202F": " ",  # narrow no-break space
    "\u2009": " ",  # thin space
    "\u200A": " ",  # hair space
}


def normalize_text(text: str) -> str:
    normalized = text
    for bad, replacement in REPLACEMENTS.items():
        normalized = normalized.replace(bad, replacement)
    return normalized


def find_issues(text: str) -> list[tuple[int, str, list[tuple[str, str | None]]]]:
    """Identify lines containing characters that need attention.

    Returns a collection of ``(line_number, line_text, hits)`` tuples where
    ``hits`` is a list of ``(character, replacement)`` pairs. ``replacement``
    is ``None`` when the character has no configured substitute.
    """

    findings: list[tuple[int, str, list[tuple[str, str | None]]]] = []
    special_chars = set(REPLACEMENTS.keys())

    for line_number, line in enumerate(text.splitlines(), start=1):
        hits: list[tuple[str, str | None]] = []
        seen_hits: set[tuple[str, str | None]] = set()
        for character in line:
            if character in special_chars:
                replacement: str | None = REPLACEMENTS.get(character)
            elif ord(character) > 127:
                replacement = None
            else:
                continue

            hit = (character, replacement)
            if hit not in seen_hits:
                seen_hits.add(hit)
                hits.append(hit)
        if hits:
            findings.append((line_number, line, hits))

    return findings


def iter_files(root: pathlib.Path) -> Iterable[pathlib.Path]:
    for path in root.rglob("*"):
        if path.is_file() and ".git" not in path.as_posix():
            yield path


def scan(root: pathlib.Path, apply: bool) -> int:
    """Scan files under ``root`` for problematic Unicode and optionally fix them.

    When ``apply`` is ``False`` (scan-only mode), this function does not modify
    any files and returns:

    * ``0`` if no issues are found.
    * ``1`` if at least one issue is reported.

    When ``apply`` is ``True`` (apply mode), matching characters are rewritten
    using configured replacements where possible. The return value then indicates
    whether any issues remain that could not be auto-fixed:

    * ``0`` if all detected issues were either fixed or none were found.
    * ``1`` if unresolved issues remain (characters without a configured
      replacement).

    Note: In apply mode, files with unresolved characters will still have their
    known replacements applied, but the function will return exit code 1 to
    indicate that manual intervention is needed for the remaining issues.
    """
    changed_files: list[pathlib.Path] = []
    reported_issues = False
    unresolved_issues = False

    for file_path in iter_files(root):
        try:
            content = file_path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            # Skip files that can't be decoded as UTF-8 or can't be read
            # (e.g., binary files, permission errors)
            continue

        findings = find_issues(content)
        if findings:
            reported_issues = True
            print(file_path)
            for line_number, line, hits in findings:
                descriptions = ", ".join(
                    f"{repr(char)} -> {repr(replacement)}" if replacement is not None else repr(char)
                    for char, replacement in hits
                )
                print(f"  L{line_number}: {descriptions}")

            # Check for unresolved issues once per file after processing all findings
            if not unresolved_issues:
                if any(
                    replacement is None
                    for _, _, hits in findings
                    for _, replacement in hits
                ):
                    unresolved_issues = True

        if apply:
            normalized = normalize_text(content)
            if normalized != content:
                file_path.write_text(normalized, encoding="utf-8")
                changed_files.append(file_path)

    if apply and changed_files:
        print("\nUpdated files:")
        for path in changed_files:
            print(f"- {path}")

    if apply:
        return 1 if unresolved_issues else 0

    return 0 if not reported_issues else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--apply",
        action="store_true",
        help="apply replacements instead of only reporting them",
    )
    parser.add_argument(
        "root",
        type=pathlib.Path,
        default=pathlib.Path("."),
        nargs="?",
        help="directory to scan (default: current directory)",
    )
    args = parser.parse_args()

    return scan(args.root, args.apply)


if __name__ == "__main__":
    raise SystemExit(main())
