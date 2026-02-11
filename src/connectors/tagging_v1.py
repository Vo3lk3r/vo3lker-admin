from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ParsedMessage:
    header: dict[str, str] = field(default_factory=dict)
    body: str = ""
    tags_raw: tuple[str, ...] = field(default_factory=tuple)
    attachments: list[dict] = field(default_factory=list)


def parse_tagging_spec_v1(*, text: str, source_path: Path) -> ParsedMessage:
    _ = source_path  # Reserved for future source-aware parsing logic.
    lines = str(text or "").splitlines()
    header = {}
    body_lines = []
    tags: list[str] = []

    # Simple header parser: Key: Value at start
    in_header = True
    for line in lines:
        if in_header:
            if not line.strip():
                in_header = False
                continue
            if ":" in line:
                key, val = line.split(":", 1)
                key = key.strip().upper()
                val = val.strip()
                if not key:
                    continue
                if key == "TAGS":
                    seen = set()
                    normalized_tags = []
                    for t in val.split(","):
                        tag = t.strip()
                        if tag and tag not in seen:
                            seen.add(tag)
                            normalized_tags.append(tag)
                    tags = normalized_tags
                else:
                    header[key] = val
            else:
                in_header = False
                body_lines.append(line)
        else:
            body_lines.append(line)

    return ParsedMessage(header=header, body="\n".join(body_lines), tags_raw=tuple(tags), attachments=[])
